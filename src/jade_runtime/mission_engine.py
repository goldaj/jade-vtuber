"""Independent, durable missions with explicitly admitted versioned plans.

The native registry contains only bounded, free, local diagnostic steps.
No arbitrary model-generated code, shell, network, or provider calls.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import json
import logging
import re
import secrets
import sqlite3
import time
from typing import Awaitable, Callable

from .action_contracts import MissionLimits
from .runtime_actions import _owner, _owner_key, _scope
from .mission_planning import (LOCAL_REASON, MAX_GOAL, MAX_STEPS, MAX_LOCAL_OUTPUT_BYTES,
                               MAX_LOCAL_OUTPUT_TOKENS, PLAN_TIMEOUT_SECONDS, LOCAL_STEP_TIMEOUT_SECONDS,
                               local_backend_revision, parse_recipe)

LOG = logging.getLogger("jade.missions")
_NAME = re.compile(r"[a-z][a-z0-9_.-]{1,39}")
_COMMAND = re.compile(r"!jade-mission\s+(lancer|liste|état|etat|pause|reprendre|annuler|confirmer|refuser)(?:\s+([a-z0-9_.-]{1,40}))?", re.I)
_ORAL = re.compile(r"(?:jade[,\s]+)?lance\s+le\s+diagnostic\s+en\s+arrière[- ]plan[.!]?", re.I)
_LIST = re.compile(r"(?:jade[,\s]+)?liste\s+les\s+missions[.!]?", re.I)
_ROUTINE_NAME = re.compile(r"[a-z][a-z0-9_-]{1,23}")
_MAX_LIVE = 16
_MAX_RESULT_BYTES = 2200
_DRAFT_TTL = 300
_MAX_DRAFTS = 16
_SCHEDULE_GRACE = 60
_CADENCES = {"quotidien": 86400, "hebdomadaire": 604800}
_EVENT_NAME = "diagnostic_reussi"
_EVENT_COOLDOWN = 300
_SCHEDULE_TIME = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)")


def _schedule_due(value, now):
    if not _SCHEDULE_TIME.fullmatch(value):
        return None
    try:
        due = datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except (ValueError, OverflowError, OSError):
        return None
    return due if now + 5 <= due <= now + 365 * 86400 else None


def _schedule_label(due):
    return datetime.fromtimestamp(due, timezone.utc).isoformat(timespec="seconds")


def _next_occurrence(due, interval, now):
    """Preserve UTC cadence and skip elapsed occurrences in O(1)."""
    return due + (int((now - due) // interval) + 1) * interval



@dataclass(frozen=True)
class StepContext:
    mission_id: str
    step_index: int
    operation_id: str
    checkpoints: tuple[tuple[str, str], ...] = field(default=(), repr=False)


@dataclass(frozen=True)
class MissionStep:
    identifier: str
    execute: Callable[[StepContext], Awaitable[dict]]
    timeout_seconds: int = 15
    replay_safe: bool = True
    provider_calls: int = 0
    cost_micros: int = 0

    def __post_init__(self):
        if (not isinstance(self.identifier, str) or not _NAME.fullmatch(self.identifier)
                or not callable(self.execute) or type(self.timeout_seconds) is not int
                or not 1 <= self.timeout_seconds <= 300
                or type(self.replay_safe) is not bool
                or type(self.provider_calls) is not int or type(self.cost_micros) is not int
                or not 0 <= self.provider_calls <= 1000
                or not 0 <= self.cost_micros <= 100_000_000
                or (self.provider_calls and not self.cost_micros)
                or (self.replay_safe and (self.provider_calls or self.cost_micros))):
            raise ValueError("invalid mission step")

    def declaration(self):
        return [self.identifier, self.timeout_seconds, self.replay_safe,
                self.provider_calls, self.cost_micros]


@dataclass(frozen=True)
class MissionPlan:
    identifier: str
    version: int
    steps: tuple[MissionStep, ...]
    limits: MissionLimits
    recipe_digest: str = ""  # preserve fingerprints of existing native plans

    def __post_init__(self):
        if (not isinstance(self.identifier, str) or not _NAME.fullmatch(self.identifier)
                or type(self.version) is not int or self.version < 1
                or not isinstance(self.steps, tuple) or not self.steps
                or not all(isinstance(step, MissionStep) for step in self.steps)
                or not isinstance(self.limits, MissionLimits)
                or (self.recipe_digest and not re.fullmatch(r"[a-f0-9]{64}", self.recipe_digest))
                or len(self.steps) > min(32, self.limits.max_steps)
                or len({step.identifier for step in self.steps}) != len(self.steps)
                or sum(step.provider_calls for step in self.steps) > self.limits.max_provider_calls
                or sum(step.cost_micros for step in self.steps) > self.limits.max_cost_micros):
            raise ValueError("invalid versioned mission plan")

    @property
    def fingerprint(self):
        data = [self.identifier, self.version, [s.declaration() for s in self.steps],
                self.limits.max_steps, self.limits.max_seconds,
                self.limits.max_provider_calls, self.limits.max_cost_micros]
        if self.recipe_digest:
            data.append(self.recipe_digest)
        return hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


def _person(db, key):
    if not _owner(db, key):
        return None
    row = db.execute("SELECT person_id FROM identities WHERE platform=? AND account_id=?", key).fetchone()
    return row["person_id"] if row is not None else None


class MissionEngine:
    """One bounded worker, durable checkpoints, no idle polling.

    Only explicitly registered trusted plans can run. A restarted instance
    never automatically replays in-flight steps or resumes queued work.
    """
    def __init__(self, store, plans, *, can_start=lambda: True, clock=time.time, local_backend=None):
        self.store, self.can_start, self.clock = store, can_start, clock
        plans = tuple(plans)
        if not plans or any(not isinstance(p, MissionPlan) for p in plans):
            raise ValueError("explicit mission plans required")
        self.plans = {p.identifier: p for p in plans}
        if len(self.plans) != len(plans) or any(p.identifier.startswith(("routine.", "custom.", "local.")) for p in plans):
            raise ValueError("duplicate mission plan")
        self.local_backend = local_backend
        self.local_revision = local_backend_revision(local_backend) if local_backend is not None else None
        self._planning = False
        self._planner_task = None
        self._wake = asyncio.Event()
        self.worker = None
        self._current = None
        self._closed = False
        with store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS jade_missions (
                id TEXT PRIMARY KEY, request_key TEXT UNIQUE,
                owner_person TEXT NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
                actor_platform TEXT NOT NULL, actor_id TEXT NOT NULL,
                plan TEXT NOT NULL, fingerprint TEXT NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('queued','running','paused','waiting_approval',
                     'succeeded','failed','cancelled','unknown')),
                created REAL NOT NULL, updated REAL NOT NULL, deadline REAL NOT NULL,
                max_steps INTEGER NOT NULL, max_calls INTEGER NOT NULL, max_cost INTEGER NOT NULL,
                next_step INTEGER NOT NULL DEFAULT 0, attempts INTEGER NOT NULL DEFAULT 0,
                reserved_calls INTEGER NOT NULL DEFAULT 0, reserved_cost INTEGER NOT NULL DEFAULT 0,
                inflight_token TEXT, replay_safe INTEGER NOT NULL DEFAULT 0,
                stop_request TEXT, reason TEXT
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS jade_mission_checkpoints (
                mission_id TEXT NOT NULL REFERENCES jade_missions(id) ON DELETE CASCADE,
                step_index INTEGER NOT NULL, step_name TEXT NOT NULL, finished REAL NOT NULL,
                result TEXT NOT NULL, PRIMARY KEY(mission_id,step_index)
            )""")

            db.execute("""CREATE TABLE IF NOT EXISTS jade_routines (
                owner_person TEXT NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
                name TEXT NOT NULL, version INTEGER NOT NULL,
                steps TEXT NOT NULL, base_fingerprint TEXT NOT NULL,
                scope TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('draft','active','paused')),
                PRIMARY KEY(owner_person,name)
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS jade_routine_schedules (
                owner_person TEXT NOT NULL, name TEXT NOT NULL, version INTEGER NOT NULL,
                actor_platform TEXT NOT NULL, actor_id TEXT NOT NULL, due REAL NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('draft','armed','queued','missed','revoked','skipped')),
                reason TEXT, mission_id TEXT,
                PRIMARY KEY(owner_person,name),
                FOREIGN KEY(owner_person,name) REFERENCES jade_routines(owner_person,name)
                    ON DELETE CASCADE
            )""")
            columns = {r["name"] for r in db.execute("PRAGMA table_info(jade_routine_schedules)")}
            for name, declaration in (
                    ("interval_seconds", "INTEGER NOT NULL DEFAULT 0 CHECK(interval_seconds IN (0,86400,604800))"),
                    ("last_due", "REAL"), ("last_state", "TEXT")):
                if name not in columns:
                    db.execute(f"ALTER TABLE jade_routine_schedules ADD COLUMN {name} {declaration}")
            db.execute("""CREATE INDEX IF NOT EXISTS idx_routine_schedule_due
                ON jade_routine_schedules(state,due)""")
            db.execute("""CREATE TABLE IF NOT EXISTS jade_mission_drafts (
                id TEXT PRIMARY KEY, owner_person TEXT NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
                scope TEXT NOT NULL, actor_platform TEXT NOT NULL, actor_id TEXT NOT NULL,
                request_key TEXT UNIQUE, goal TEXT NOT NULL, recipe TEXT NOT NULL,
                fingerprint TEXT NOT NULL, created REAL NOT NULL, expires REAL NOT NULL,
                state TEXT NOT NULL CHECK(state IN ('pending','admitted')),
                mission_id TEXT
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS idx_mission_drafts_owner
                ON jade_mission_drafts(owner_person,state,expires)""")
            db.execute("""CREATE TABLE IF NOT EXISTS jade_routine_events (
                owner_person TEXT NOT NULL, name TEXT NOT NULL, version INTEGER NOT NULL,
                actor_platform TEXT NOT NULL, actor_id TEXT NOT NULL,
                event_type TEXT NOT NULL CHECK(event_type='diagnostic_reussi'),
                state TEXT NOT NULL CHECK(state IN ('draft','armed','revoked')),
                last_at REAL, last_state TEXT, reason TEXT, mission_id TEXT,
                PRIMARY KEY(owner_person,name),
                FOREIGN KEY(owner_person,name) REFERENCES jade_routines(owner_person,name)
                    ON DELETE CASCADE
            )""")

    def _routine_plan(self, name, version, steps, fingerprint):
        base = self.plans.get("diagnostic")
        if (base is None or base.fingerprint != fingerprint
                or base.limits.max_provider_calls or base.limits.max_cost_micros):
            return None
        available = {s.identifier: s for s in base.steps if s.replay_safe
                     and not s.provider_calls and not s.cost_micros}
        if (not isinstance(steps, list) or not 1 <= len(steps) <= min(8, base.limits.max_steps)
                or any(not isinstance(s, str) or s not in available for s in steps)
                or len(set(steps)) != len(steps)):
            return None
        return MissionPlan("routine." + name, version, tuple(available[s] for s in steps),
                           base.limits)

    def _native_actions(self):
        return {f"{plan.identifier}.{step.identifier}": (plan, step)
                for plan in self.plans.values()
                if not plan.limits.max_provider_calls and not plan.limits.max_cost_micros
                for step in plan.steps if step.replay_safe and not step.provider_calls and not step.cost_micros}

    def _compile_custom(self, identifier, goal, raw):
        if self.local_backend is None:
            raise ValueError("no local mission backend")
        revision = local_backend_revision(self.local_backend)
        if revision != self.local_revision or not isinstance(goal, str) or not 1 <= len(goal) <= MAX_GOAL:
            raise ValueError("local adapter revision or goal incompatible")
        native = self._native_actions()
        recipe = parse_recipe(raw, {*native, LOCAL_REASON})
        steps, dependencies = [], []
        for index, recipe_step in enumerate(recipe.steps):
            name = f"step{index + 1:02d}"
            if recipe_step.action == LOCAL_REASON:
                async def reason(context, instruction=recipe_step.instruction):
                    if local_backend_revision(self.local_backend) != revision:
                        raise ValueError("local adapter changed")
                    result = await self.local_backend.reason(
                        goal, instruction, checkpoints=context.checkpoints,
                        max_output_tokens=MAX_LOCAL_OUTPUT_TOKENS)
                    if (not isinstance(result, str) or not result.strip()
                            or len(result.encode("utf-8")) > MAX_LOCAL_OUTPUT_BYTES):
                        raise ValueError("invalid local result")
                    return {"text": result.strip()}
                steps.append(MissionStep(name, reason, timeout_seconds=LOCAL_STEP_TIMEOUT_SECONDS))
                dependencies.append(LOCAL_REASON)
            else:
                plan, action = native[recipe_step.action]
                steps.append(MissionStep(name, action.execute, timeout_seconds=action.timeout_seconds))
                dependencies.append(plan.fingerprint)
        canonical = recipe.canonical()
        digest = hashlib.sha256(json.dumps([revision, goal, canonical, dependencies],
                                           ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
        plan = MissionPlan("custom." + identifier, 1, tuple(steps),
                           MissionLimits(len(steps) + 2, recipe.max_seconds, 0, 0), digest)
        return plan, canonical

    async def propose_custom(self, incoming, *, valid=lambda: True):
        """One explicit private local planning request; persist draft, never execute.

        Not exposed as a tool or user route while the release lock is off.
        The future authenticated local caller supplies the original human goal.
        """
        if not self.running or self.local_backend is None:
            return {"status": "indisponible"}
        if incoming.system_initiative or not valid():
            return {"status": "refusé"}
        goal = incoming.text.strip()
        key = _owner_key(incoming)
        if key is None or not 1 <= len(goal) <= MAX_GOAL:
            return {"status": "refusé"}
        if self._planning or self._current is not None:
            return {"status": "occupé"}
        self._planning = True
        try:
            with self.store.transaction() as db:
                db.execute("BEGIN IMMEDIATE")
                person = _person(db, key)
                if person is None or not valid():
                    return {"status": "refusé"}
                self._expire(db)
                scope = _scope(incoming, key)
                request = (hashlib.sha256(json.dumps(
                    [scope, incoming.message_id], separators=(",", ":")).encode()).hexdigest()
                    if incoming.message_id else None)
                if request:
                    prior = db.execute("SELECT id,state,mission_id,recipe,expires FROM jade_mission_drafts WHERE request_key=?",
                                       (request,)).fetchone()
                    if prior is not None:
                        return {"status": prior["state"], "draft_id": prior["id"],
                                "mission_id": prior["mission_id"], "recipe": json.loads(prior["recipe"]),
                                "expires": prior["expires"]}
                count = db.execute("SELECT count(*) FROM jade_mission_drafts WHERE owner_person=? AND state='pending'",
                                   (person,)).fetchone()[0]
                if count >= _MAX_DRAFTS:
                    return {"status": "limite_atteinte"}
            if not valid() or not self.running or not self.can_start():
                return {"status": "occupé"}
            if local_backend_revision(self.local_backend) != self.local_revision:
                return {"status": "indisponible"}
            actions = tuple(sorted({*self._native_actions(), LOCAL_REASON}))
            self._planner_task = asyncio.create_task(self.local_backend.propose_plan(
                goal, actions=actions, max_steps=MAX_STEPS, max_output_tokens=2048),
                name="jade-local-mission-planner")
            async with asyncio.timeout(PLAN_TIMEOUT_SECONDS):
                raw = await self._planner_task
            identifier = secrets.token_hex(6)
            plan, canonical = self._compile_custom(identifier, goal, raw)
            with self.store.transaction() as db:
                db.execute("BEGIN IMMEDIATE")
                if not self.running or not valid() or _person(db, key) != person:
                    return {"status": "annulé"}
                now = self.clock()
                db.execute("""INSERT INTO jade_mission_drafts
                    (id,owner_person,scope,actor_platform,actor_id,request_key,goal,recipe,fingerprint,
                     created,expires,state) VALUES(?,?,?,?,?,?,?,?,?,?,?,'pending')""",
                    (identifier, person, scope, *key, request, goal, canonical, plan.fingerprint,
                     now, now + _DRAFT_TTL))
            return {"status": "confirmation_requise", "draft_id": identifier, "recipe": json.loads(canonical),
                    "expires": now + _DRAFT_TTL, "max_attempts": plan.limits.max_steps,
                    "max_api_calls": 0, "max_cost_micros": 0,
                    "confirm": "!jade-mission confirmer " + identifier}
        except asyncio.CancelledError:
            raise
        except (ValueError, TypeError, UnicodeError, OSError, sqlite3.Error, RuntimeError, TimeoutError, RecursionError):
            return {"status": "indisponible"}
        finally:
            self._planner_task = None
            self._planning = False
            self.notify()

    def _confirm_custom(self, db, incoming, person, key, identifier, *, reject=False):
        if not re.fullmatch(r"[a-f0-9]{12}", identifier):
            return "Brouillon inconnu ou non autorisé."
        row = db.execute("SELECT * FROM jade_mission_drafts WHERE id=? AND owner_person=? AND scope=?",
                         (identifier, person, _scope(incoming, key))).fetchone()
        if row is None or (row["actor_platform"], row["actor_id"]) != key:
            return "Brouillon inconnu ou non autorisé."
        if row["state"] == "admitted":
            return f"Brouillon déjà traité : mission {row['mission_id']}."
        if row["expires"] <= self.clock():
            return "Brouillon expiré."
        if reject:
            db.execute("DELETE FROM jade_mission_drafts WHERE id=?", (identifier,))
            return "Brouillon refusé ; aucun travail lancé."
        try:
            plan, _ = self._compile_custom(identifier, row["goal"], row["recipe"])
        except (ValueError, TypeError):
            return "Confirmation refusée : plan ou modèle local indisponible."
        if row["fingerprint"] != plan.fingerprint:
            return "Confirmation refusée : version du plan ou modèle modifiée."
        request = hashlib.sha256(("custom-draft:" + identifier).encode()).hexdigest()
        outcome, mission_id, _ = self._enqueue(db, person, key, plan, request)
        if outcome not in ("queued", "duplicate"):
            return "Confirmation refusée : capacité ou admission indisponible."
        db.execute("UPDATE jade_mission_drafts SET state='admitted',mission_id=? WHERE id=?",
                   (mission_id, identifier))
        return f"Mission {mission_id} enregistrée (plan personnalisé confirmé). En attente."

    def _plan(self, db, person, name):
        if name.startswith("custom."):
            identifier = name[7:]
            row = db.execute("SELECT goal,recipe,fingerprint FROM jade_mission_drafts WHERE id=? AND owner_person=? AND state='admitted'",
                             (identifier, person)).fetchone()
            if row is None:
                return None
            try:
                plan, _ = self._compile_custom(identifier, row["goal"], row["recipe"])
                return plan if plan.fingerprint == row["fingerprint"] else None
            except (ValueError, TypeError):
                return None
        if not name.startswith("routine."):
            return self.plans.get(name)
        row = db.execute("SELECT * FROM jade_routines WHERE owner_person=? AND name=? AND state='active'",
                         (person, name[8:])).fetchone()
        if row is None:
            return None
        return self._routine_plan(row["name"], row["version"], json.loads(row["steps"]),
                                  row["base_fingerprint"])

    def _routine_command(self, db, incoming, person, key, raw):
        parts = raw.split()
        op = parts[1].casefold() if len(parts) >= 2 else ""
        if op == "liste" and len(parts) == 2:
            rows = db.execute("""SELECT r.name,r.version,r.state,r.steps,
                    s.state AS schedule_state,s.due,s.reason,s.interval_seconds,s.last_state,
                    e.event_type,e.state AS event_state,e.last_state AS event_last_state
                FROM jade_routines r LEFT JOIN jade_routine_schedules s
                ON s.owner_person=r.owner_person AND s.name=r.name AND s.version=r.version
                LEFT JOIN jade_routine_events e
                ON e.owner_person=r.owner_person AND e.name=r.name AND e.version=r.version
                WHERE r.owner_person=? ORDER BY r.name LIMIT 16""", (person,)).fetchall()
            return ("\n".join(f"{r['name']} v{r['version']} : {r['state']} {r['steps']}"
                              + (f" ; calendrier {_schedule_label(r['due'])} : {r['schedule_state']}"
                                 + (f" ; période {r['interval_seconds']} s UTC ; dernier {r['last_state']}"
                                    if r['interval_seconds'] else "")
                                 + (f" ({r['reason']})" if r['reason'] else "")
                                 if r['due'] is not None else "")
                              + (f" ; événement {r['event_type']} : {r['event_state']}"
                                 + (f" ; dernier {r['event_last_state']}" if r['event_last_state'] else "")
                                 if r["event_type"] else "")
                              for r in rows) or "Aucune routine.")
        name = parts[2].casefold() if len(parts) >= 3 else ""
        if not _ROUTINE_NAME.fullmatch(name):
            return "Routine refusée : nom invalide."
        row = db.execute("SELECT * FROM jade_routines WHERE owner_person=? AND name=?",
                         (person, name)).fetchone()
        scope = _scope(incoming, key)
        if op in ("simuler", "proposer") and len(parts) in (4, 5, 6):
            event_type = _EVENT_NAME if len(parts) == 5 and parts[4] == _EVENT_NAME else None
            due = _schedule_due(parts[4], self.clock()) if len(parts) >= 5 and event_type is None else None
            interval = _CADENCES.get(parts[5], -1) if len(parts) == 6 else 0
            if (len(parts) >= 5 and event_type is None and due is None) or interval < 0:
                return "Routine refusée : date future ISO 8601 avec fuseau, 5 s à 365 j, puis quotidien/hebdomadaire optionnel ; ou diagnostic_reussi."
            base = self.plans.get("diagnostic")
            steps = parts[3].casefold().split(",")
            version = 1 if row is None else row["version"] + 1
            plan = self._routine_plan(name, version, steps, base.fingerprint) if base else None
            if plan is None:
                return "Routine refusée : étapes locales invalides, payantes ou répétées."
            preview = f"{name} v{version} : " + " puis ".join(steps) + " ; 0 appel, 0 coût."
            if due is not None:
                preview += ((" À partir du " if interval else " Une fois le ") + _schedule_label(due)
                            + (" (UTC), toutes les 24 h." if interval == 86400 else
                               " (UTC), tous les 7 jours." if interval == 604800 else " (UTC).")
                            + " Aucune reprise rétroactive.")
            elif event_type:
                preview += " Après un nouveau diagnostic manuel réussi ; délai minimal 5 min, aucune cascade."
            if op == "simuler":
                return "Simulation sans exécution : " + preview
            if row is not None and row["state"] == "active":
                return "Routine refusée : mettre en pause avant modification."
            if row is None and db.execute("SELECT count(*) FROM jade_routines WHERE owner_person=?",
                                          (person,)).fetchone()[0] >= 16:
                return "Routine refusée : limite atteinte."
            db.execute("""INSERT INTO jade_routines(owner_person,name,version,steps,base_fingerprint,scope,state)
                VALUES(?,?,?,?,?,?,'draft') ON CONFLICT(owner_person,name) DO UPDATE SET
                version=excluded.version,steps=excluded.steps,base_fingerprint=excluded.base_fingerprint,
                scope=excluded.scope,state='draft'""",
                (person, name, version, json.dumps(steps), base.fingerprint, scope))
            db.execute("DELETE FROM jade_routine_schedules WHERE owner_person=? AND name=?",
                       (person, name))
            db.execute("DELETE FROM jade_routine_events WHERE owner_person=? AND name=?", (person, name))
            if due is not None:
                db.execute("""INSERT INTO jade_routine_schedules
                    (owner_person,name,version,actor_platform,actor_id,due,interval_seconds,state)
                    VALUES(?,?,?,?,?,?,?,'draft')""", (person, name, version, *key, due, interval))
            elif event_type:
                db.execute("""INSERT INTO jade_routine_events
                    (owner_person,name,version,actor_platform,actor_id,event_type,state)
                    VALUES(?,?,?,?,?,?,'draft')""", (person, name, version, *key, event_type))
            return "Brouillon : " + preview + f" Confirmer : !jade-routine activer {name} {version}"
        if row is None:
            return "Routine inconnue."
        if op == "activer" and len(parts) == 4:
            if (parts[3] != str(row["version"]) or row["state"] != "draft"
                    or row["scope"] != scope
                    or self._routine_plan(name, row["version"], json.loads(row["steps"]),
                                          row["base_fingerprint"]) is None):
                return "Activation refusée : brouillon, version, canal ou plan incompatible."
            schedule = db.execute("""SELECT * FROM jade_routine_schedules
                WHERE owner_person=? AND name=?""", (person, name)).fetchone()
            if schedule is not None and (schedule["state"] != "draft"
                    or schedule["version"] != row["version"] or schedule["due"] <= self.clock()
                    or (schedule["actor_platform"], schedule["actor_id"]) != key):
                return "Activation refusée : échéance, version ou autorité du calendrier."
            event = db.execute("SELECT * FROM jade_routine_events WHERE owner_person=? AND name=?",
                               (person, name)).fetchone()
            if event is not None and (event["state"] != "draft" or event["version"] != row["version"]
                    or (event["actor_platform"], event["actor_id"]) != key):
                return "Activation refusée : événement, version ou autorité incompatible."
            db.execute("UPDATE jade_routines SET state='active' WHERE owner_person=? AND name=?",
                       (person, name))
            if event is not None:
                db.execute("UPDATE jade_routine_events SET state='armed' WHERE owner_person=? AND name=?",
                           (person, name))
                return f"Routine {name} v{row['version']} active ; événement diagnostic manuel réussi."
            if schedule is not None:
                db.execute("""UPDATE jade_routine_schedules SET state='armed'
                    WHERE owner_person=? AND name=?""", (person, name))
                self.notify()
                mode = "récurrence UTC" if schedule["interval_seconds"] else "lancement unique"
                return f"Routine {name} v{row['version']} active ; {mode} prévu le {_schedule_label(schedule['due'])} (UTC)."
            return f"Routine {name} v{row['version']} active ; aucun lancement automatique."
        if op == "lancer" and len(parts) == 3:
            return self._launch(db, incoming, person, key, "routine." + name)
        if op == "pause" and len(parts) == 3:
            db.execute("UPDATE jade_routines SET state='paused' WHERE owner_person=? AND name=?",
                       (person, name))
            db.execute("""UPDATE jade_routine_schedules SET state='revoked',reason='routine_paused'
                WHERE owner_person=? AND name=? AND state IN ('draft','armed')""",
                       (person, name))
            db.execute("""UPDATE jade_routine_events SET state='revoked',reason='routine_paused'
                WHERE owner_person=? AND name=? AND state IN ('draft','armed')""", (person, name))
            db.execute("""UPDATE jade_missions SET state='cancelled',reason='routine_paused',updated=?
                WHERE owner_person=? AND plan=? AND state IN ('queued','paused','waiting_approval')""",
                       (self.clock(), person, "routine." + name))
            self.notify()
            return "Routine en pause ; aucune nouvelle étape. Un résultat tardif sera écarté."
        return "Commande routine inconnue."

    @property
    def running(self):
        return not self._closed and self.worker is not None and not self.worker.done()

    def notify(self):
        self._wake.set()

    def _expire(self, db):
        now = self.clock()
        db.execute("""UPDATE jade_missions SET state='failed', reason='deadline', updated=?
                      WHERE state IN ('queued','paused','waiting_approval') AND deadline<=?""", (now, now))
        # Keep uncertain effects for reconciliation; completed diagnostics
        # have limited retention and contain no conversational input.
        db.execute("""DELETE FROM jade_missions WHERE state IN ('succeeded','failed','cancelled')
                      AND updated<?""", (now - 90 * 86400,))
        db.execute("DELETE FROM jade_mission_drafts WHERE state='pending' AND expires<=?", (now,))
        db.execute("""DELETE FROM jade_mission_drafts WHERE state='admitted'
                      AND NOT EXISTS (SELECT 1 FROM jade_missions WHERE id=jade_mission_drafts.mission_id)""")

    async def start(self):
        if self.worker is not None:
            raise RuntimeError("mission worker already started")
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            now = self.clock()
            db.execute("""UPDATE jade_missions SET state=CASE WHEN replay_safe=1 THEN 'paused' ELSE 'unknown' END,
                       reason='interrupted_restart', updated=?, inflight_token=NULL, stop_request=NULL
                       WHERE state='running'""", (now,))
            db.execute("""UPDATE jade_missions SET state='paused', reason='restart_requires_resume', updated=?
                       WHERE state='queued'""", (now,))
            # No catch-up after downtime, even within the running grace period.
            for row in db.execute("SELECT * FROM jade_routine_schedules WHERE state='armed' AND due<=?", (now,)).fetchall():
                self._settle_schedule(db, row, "missed", "offline_restart", None, now)
            self._expire(db)
        self._closed = False
        self.worker = asyncio.create_task(self._run(), name="jade-mission-worker")

    def begin_shutdown(self):
        self._closed = True
        if self._planner_task is not None and not self._planner_task.done():
            self._planner_task.cancel()
        if self._current is not None and not self._current[1].done():
            self._current[1].cancel()
        self.notify()

    async def close(self):
        self.begin_shutdown()
        planner = self._planner_task
        if planner is not None:
            # Await the real provider task, not just the caller's result.
            # A non-cooperative local adapter is an activation blocker.
            await asyncio.wait_for(asyncio.shield(
                asyncio.gather(planner, return_exceptions=True)), timeout=5)
        if self.worker is not None:
            # Await cleanup; never claim stopped if a handler ignores cancellation.
            await asyncio.wait_for(asyncio.shield(self.worker), timeout=5)
            self.worker = None

    def _enqueue(self, db, person, key, plan, request):
        # Paid or effectful plans need a separately authorized admission.
        if (plan.limits.max_provider_calls or plan.limits.max_cost_micros
                or any(not step.replay_safe for step in plan.steps)):
            return "inadmissible", None, None
        if request:
            prior = db.execute("SELECT id,state FROM jade_missions WHERE request_key=?", (request,)).fetchone()
            if prior is not None:
                return "duplicate", prior["id"], prior["state"]
        count = db.execute("""SELECT count(*) FROM jade_missions WHERE state IN
                           ('queued','running','paused','waiting_approval','unknown')""").fetchone()[0]
        if count >= _MAX_LIVE:
            return "capacity", None, None
        identifier = secrets.token_hex(6)
        now = self.clock()
        limits = plan.limits
        db.execute("""INSERT INTO jade_missions
            (id,request_key,owner_person,actor_platform,actor_id,plan,fingerprint,state,created,updated,
             deadline,max_steps,max_calls,max_cost)
            VALUES(?,?,?,?,?,?,?,'queued',?,?,?,?,?,?)""",
            (identifier, request, person, *key, plan.identifier, plan.fingerprint,
             now, now, now + limits.max_seconds, limits.max_steps,
             limits.max_provider_calls, limits.max_cost_micros))
        self.notify()
        return "queued", identifier, "queued"

    def _launch(self, db, incoming, person, key, name):
        if name.startswith("custom."):
            return "Mission personnalisée : confirmer un nouveau brouillon."
        plan = self._plan(db, person, name)
        if plan is None:
            return "Mission inconnue. Plans autorisés : " + ", ".join(sorted(self.plans)) + "."
        request = (hashlib.sha256(json.dumps([_scope(incoming, key), incoming.message_id, name],
                    separators=(",", ":")).encode()).hexdigest() if incoming.message_id else None)
        outcome, identifier, state = self._enqueue(db, person, key, plan, request)
        if outcome == "inadmissible":
            return "Mission indisponible : admission spécifique non raccordée."
        if outcome == "duplicate":
            return f"Mission {identifier} déjà enregistrée : {state}."
        if outcome == "capacity":
            return "Limite de missions atteinte ; aucune nouvelle mission lancée."
        return f"Mission {identifier} enregistrée ({name}). En attente, résultat non encore disponible."

    def _settle_schedule(self, db, row, state, reason, identifier, now):
        interval = row["interval_seconds"]
        next_due = row["due"]
        next_state = state
        if interval and state != "revoked":
            next_due = _next_occurrence(row["due"], interval, now)
            next_state = "armed"
        db.execute("""UPDATE jade_routine_schedules
            SET state=?,due=?,last_due=?,last_state=?,reason=?,mission_id=?
            WHERE owner_person=? AND name=? AND state='armed'""",
            (next_state, next_due, row["due"], state, reason, identifier,
             row["owner_person"], row["name"]))

    def _automatic_admission(self, db, row, request):
        person, name = row["owner_person"], row["name"]
        key = (row["actor_platform"], row["actor_id"])
        plan = self._plan(db, person, "routine." + name)
        if _person(db, key) != person:
            return "revoked", "authority_revoked", None
        if plan is None or plan.version != row["version"]:
            return "revoked", "plan_changed", None
        if db.execute("""SELECT 1 FROM jade_missions WHERE owner_person=? AND plan=?
                AND state IN ('queued','running','paused','waiting_approval','unknown') LIMIT 1""",
                (person, plan.identifier)).fetchone():
            return "skipped", "overlap", None
        outcome, identifier, _ = self._enqueue(db, person, key, plan, request)
        return ("queued", None, identifier) if outcome in ("queued", "duplicate") else ("skipped", outcome, None)

    def _diagnostic_event(self, db, person, mission_id, now):
        """One trusted event: a committed native diagnostic, never a routine.

        No event history is replayed. A rate limit and overlap guard bound work.
        """
        for row in db.execute("""SELECT * FROM jade_routine_events WHERE owner_person=?
                AND state='armed' AND event_type=? ORDER BY name LIMIT 16""",
                (person, _EVENT_NAME)).fetchall():
            if row["last_at"] is not None and now - row["last_at"] < _EVENT_COOLDOWN:
                continue
            request = hashlib.sha256(json.dumps(
                ["event", mission_id, person, row["name"], row["version"]],
                separators=(",", ":")).encode()).hexdigest()
            state, reason, identifier = self._automatic_admission(db, row, request)
            db.execute("""UPDATE jade_routine_events SET state=?,last_at=?,last_state=?,reason=?,mission_id=?
                WHERE owner_person=? AND name=? AND state='armed'""",
                ("revoked" if state == "revoked" else "armed", now, state, reason, identifier, person, row["name"]))

    def _admit_scheduled(self, db):
        """One durable admission per approved occurrence, no retry/backlog."""
        now = self.clock()
        rows = db.execute("""SELECT * FROM jade_routine_schedules
            WHERE state='armed' AND due<=? ORDER BY due,owner_person,name LIMIT 16""", (now,)).fetchall()
        for row in rows:
            if now - row["due"] > _SCHEDULE_GRACE:
                state, reason, identifier = "missed", "late", None
            else:
                request = hashlib.sha256(json.dumps(
                    ["schedule", row["owner_person"], row["name"], row["version"], row["due"]],
                    separators=(",", ":")).encode()).hexdigest()
                state, reason, identifier = self._automatic_admission(db, row, request)
            self._settle_schedule(db, row, state, reason, identifier, now)

    def observations(self, incoming, target="", offset=0):
        """Bounded, private read of committed checkpoints and schedule state.

        No expiry/claim, no prompts, no account IDs or operation fingerprints.
        A recorded checkpoint proves local completion, never human reception.
        """
        if (type(offset) is not int or not 0 <= offset < 1000
                or not isinstance(target, str) or (target and not re.fullmatch(r"[a-f0-9]{12}", target))):
            return {"status": "refusé"}
        key = _owner_key(incoming)
        with self.store.transaction() as db:
            db.execute("BEGIN")
            person = _person(db, key)
            if person is None:
                return {"status": "refusé"}
            if not target:
                rows = db.execute("""SELECT id,plan,state,created,updated,deadline,next_step,reason
                    FROM jade_missions WHERE owner_person=? ORDER BY created DESC,id DESC
                    LIMIT 11 OFFSET ?""", (person, offset)).fetchall()
                routines = db.execute("""SELECT r.name,r.version,r.state,s.state AS schedule_state,
                        s.due,s.reason AS schedule_reason,s.mission_id,s.interval_seconds,s.last_due,s.last_state,
                        e.event_type,e.state AS event_state,e.last_at AS event_last_at,
                        e.last_state AS event_last_state,e.reason AS event_reason,e.mission_id AS event_mission_id
                    FROM jade_routines r LEFT JOIN jade_routine_schedules s
                    ON s.owner_person=r.owner_person AND s.name=r.name AND s.version=r.version
                    LEFT JOIN jade_routine_events e
                    ON e.owner_person=r.owner_person AND e.name=r.name AND e.version=r.version
                    WHERE r.owner_person=? ORDER BY r.name LIMIT 16""", (person,)).fetchall()
                return {"status": "ok", "source": "committed_local_state",
                        "missions": [dict(row) for row in rows[:10]],
                        "next_offset": offset + 10 if len(rows) > 10 else None,
                        "routines": [dict(row) for row in routines],
                        "available_plans": sorted(self.plans)}
            mission = db.execute("""SELECT id,plan,state,created,updated,deadline,next_step,reason,
                        reserved_calls,reserved_cost FROM jade_missions WHERE owner_person=? AND id=?""",
                        (person, target)).fetchone()
            if mission is None:
                return {"status": "indisponible"}
            checkpoints = db.execute("""SELECT step_index,step_name,finished,result
                    FROM jade_mission_checkpoints WHERE mission_id=? ORDER BY step_index
                    LIMIT 5 OFFSET ?""", (target, offset)).fetchall()
            return {"status": "ok", "source": "committed_local_checkpoints",
                    "mission": dict(mission),
                    "checkpoints": [{"step_index": r["step_index"], "step_name": r["step_name"],
                                     "finished": r["finished"], "result": json.loads(r["result"])}
                                    for r in checkpoints[:4]],
                    "next_offset": offset + 4 if len(checkpoints) > 4 else None}

    def command(self, incoming, *, valid=lambda: True):
        raw = incoming.text.strip()
        routine = raw.split(maxsplit=1)[0].casefold() == "!jade-routine" if raw else False
        match = _COMMAND.fullmatch(raw)
        if routine:
            operation, target = "routine", ""
        elif match:
            operation, target = match[1].casefold(), (match[2] or "").casefold()
        elif _ORAL.fullmatch(raw):
            operation, target = "lancer", "diagnostic"
        elif _LIST.fullmatch(raw):
            operation, target = "liste", ""
        else:
            return None
        if not self.running or not valid() or incoming.system_initiative:
            return "Missions indisponibles."
        key = _owner_key(incoming)
        cancel_id = None
        try:
            with self.store.transaction() as db:
                db.execute("BEGIN IMMEDIATE")
                person = _person(db, key)
                if person is None or not valid():
                    return "Mission refusée : identité privée propriétaire requise."
                self._expire(db)
                if operation == "routine":
                    return self._routine_command(db, incoming, person, key, raw)
                if operation in ("confirmer", "refuser"):
                    return self._confirm_custom(db, incoming, person, key, target, reject=operation == "refuser")
                if operation == "lancer":
                    return self._launch(db, incoming, person, key, target)
                if operation == "liste":
                    rows = db.execute("""SELECT id,plan,state,next_step FROM jade_missions
                          WHERE owner_person=? ORDER BY created DESC,id DESC LIMIT 10""", (person,)).fetchall()
                    return ("\n".join(f"{r['id']} : {r['plan']} — {r['state']} ({r['next_step']} étapes)"
                                      for r in rows) or "Aucune mission enregistrée.")
                row = db.execute("SELECT * FROM jade_missions WHERE id=? AND owner_person=?",
                                 (target, person)).fetchone()
                if row is None:
                    return "Mission inconnue ou non autorisée."
                if operation in ("état", "etat"):
                    results = db.execute("""SELECT step_name,result FROM jade_mission_checkpoints
                          WHERE mission_id=? ORDER BY step_index LIMIT 32""", (target,)).fetchall()
                    summary = json.dumps({r["step_name"]: json.loads(r["result"]) for r in results},
                                         ensure_ascii=False, separators=(",", ":"))[:1800]
                    return (f"Mission {target} : {row['state']}, {row['next_step']} étapes confirmées, "
                            f"{row['reserved_calls']} appels réservés, {row['reserved_cost']} µ€ réservés."
                            + (f" Motif : {row['reason']}." if row["reason"] else "")
                            + (" Résultats locaux : " + summary if results else ""))
                state = row["state"]
                now = self.clock()
                if operation == "reprendre":
                    plan = self._plan(db, row["owner_person"], row["plan"])
                    if (state != "paused" or plan is None or row["fingerprint"] != plan.fingerprint
                            or row["attempts"] >= row["max_steps"] or row["deadline"] <= now):
                        return f"Reprise refusée : {state}, limites ou version du plan."
                    # A newly verified owner explicitly adopts the paused plan.
                    db.execute("""UPDATE jade_missions SET state='queued', updated=?, reason=NULL,
                                  actor_platform=?, actor_id=? WHERE id=?""", (now, *key, target))
                    answer = f"Mission {target} remise en attente."
                elif operation in ("pause", "annuler"):
                    desired = "paused" if operation == "pause" else "cancelled"
                    if state == "running":
                        db.execute("UPDATE jade_missions SET stop_request=?,updated=? WHERE id=?",
                                   (desired, now, target))
                        cancel_id = target
                        answer = f"Arrêt demandé pour {target} ; attendre la confirmation de l'état."
                    elif state in ("queued", "paused", "waiting_approval"):
                        db.execute("UPDATE jade_missions SET state=?,updated=?,reason=? WHERE id=?",
                                   (desired, now, "owner_request", target))
                        answer = f"Mission {target} : {desired}."
                    else:
                        return f"Mission {target} : {state}, aucun nouvel effet."
                else:
                    return "Commande inconnue."
            if cancel_id and self._current is not None and self._current[0] == cancel_id:
                self._current[1].cancel()
            self.notify()
            return answer
        except Exception:
            LOG.warning("Mission command unavailable; no contents logged")
            return "Mission indisponible ; aucun résultat confirmé."

    def _claim(self, *, report_id=None):
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            if self._closed:
                return None
            if report_id is None:
                self._expire(db)
                self._admit_scheduled(db)
                if self._planning or not self.can_start():
                    return None
                rows = db.execute("""SELECT * FROM jade_missions WHERE state='queued'
                                      ORDER BY created,id LIMIT 16""").fetchall()
            else:
                # A manual report never runs the scheduler or claims another
                # job, even if a routine was armed in an older installation.
                rows = db.execute("""SELECT * FROM jade_missions WHERE state='queued'
                                      AND id=? AND plan IN ('report.diagnostic','report.bilan_local')""",
                                  (report_id,)).fetchall()
            for row in rows:
                now = self.clock()
                identifier = row["id"]
                key = (row["actor_platform"], row["actor_id"])
                plan = self._plan(db, row["owner_person"], row["plan"])
                index = row["next_step"]
                reason = None
                if _person(db, key) != row["owner_person"]:
                    reason = "authority_revoked"
                elif plan is None or row["fingerprint"] != plan.fingerprint:
                    reason = "plan_changed"
                elif index >= len(plan.steps) or row["attempts"] >= row["max_steps"]:
                    reason = "step_limit"
                elif row["deadline"] <= now:
                    reason = "deadline"
                if reason:
                    db.execute("UPDATE jade_missions SET state='failed',reason=?,updated=? WHERE id=?",
                               (reason, now, identifier))
                    continue
                step = plan.steps[index]
                calls = row["reserved_calls"] + step.provider_calls
                cost = row["reserved_cost"] + step.cost_micros
                if (calls > row["max_calls"] or cost > row["max_cost"]
                        or calls or cost or not step.replay_safe):
                    # Current admitted plans are strictly free/replay-safe.
                    db.execute("UPDATE jade_missions SET state='failed',reason='admission_limit',updated=? WHERE id=?",
                               (now, identifier))
                    continue
                token = secrets.token_hex(16)
                db.execute("""UPDATE jade_missions SET state='running',updated=?,attempts=attempts+1,
                              reserved_calls=?,reserved_cost=?,inflight_token=?,replay_safe=?,
                              stop_request=NULL,reason=NULL WHERE id=?""",
                           (now, calls, cost, token, int(step.replay_safe), identifier))
                previous = ()
                if row["plan"].startswith("custom."):
                    previous = tuple((r["step_name"], r["result"]) for r in db.execute(
                        "SELECT step_name,result FROM jade_mission_checkpoints WHERE mission_id=? AND step_index<? ORDER BY step_index LIMIT 8",
                        (identifier, index)))
                context = StepContext(identifier, index, hashlib.sha256(
                    f"{identifier}:{index}:{row['fingerprint']}".encode()).hexdigest(), previous)
                return (identifier, token, plan, step, context, min(step.timeout_seconds, row["deadline"] - now))
        return None

    def _settle(self, claimed, result, failure):
        identifier, token, plan, step, context, _timeout = claimed
        now = self.clock()
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM jade_missions WHERE id=? AND inflight_token=? AND state='running'",
                             (identifier, token)).fetchone()
            if row is None:
                return
            if row["stop_request"] or self._closed:
                state = (row["stop_request"] or "paused") if step.replay_safe else "unknown"
                reason = "owner_request" if row["stop_request"] else "shutdown"
            elif _person(db, (row["actor_platform"], row["actor_id"])) != row["owner_person"]:
                state, reason = "failed" if step.replay_safe else "unknown", "authority_revoked"
            elif row["plan"].startswith(("routine.", "custom.")) and (
                    (current := self._plan(db, row["owner_person"], row["plan"])) is None
                    or current.fingerprint != row["fingerprint"]):
                state, reason = "cancelled", "routine_revoked" if row["plan"].startswith("routine.") else "plan_changed"
            elif now >= row["deadline"] or failure:
                state, reason = ("failed" if step.replay_safe else "unknown",
                                 failure or "deadline")
            else:
                db.execute("""INSERT INTO jade_mission_checkpoints
                      (mission_id,step_index,step_name,finished,result) VALUES(?,?,?,?,?)""",
                           (identifier, context.step_index, step.identifier, now, result))
                next_index = context.step_index + 1
                state = "succeeded" if next_index == len(plan.steps) else "queued"
                db.execute("UPDATE jade_missions SET next_step=? WHERE id=?", (next_index, identifier))
                reason = None
            db.execute("""UPDATE jade_missions SET state=?,reason=?,updated=?,inflight_token=NULL,
                          stop_request=NULL WHERE id=?""", (state, reason, now, identifier))
            if state == "succeeded" and row["plan"] == "diagnostic":
                self._diagnostic_event(db, row["owner_person"], identifier, now)

    async def _step(self, claimed):
        _id, _token, _plan, step, context, timeout = claimed
        result, failure = None, None
        try:
            async with asyncio.timeout(timeout):
                raw = await step.execute(context)
            if not isinstance(raw, dict):
                raise ValueError("invalid step result")
            result = json.dumps(raw, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            if len(result.encode("utf-8")) > _MAX_RESULT_BYTES:
                raise ValueError("step result too large")
        except asyncio.CancelledError:
            failure = "interrupted"
        except TimeoutError:
            failure = "timeout"
        except Exception:
            failure = "step_failed"
        return result, failure

    def _next_deadline(self):
        with self.store.transaction() as db:
            row = db.execute("""SELECT min(due) FROM (
                SELECT deadline AS due FROM jade_missions WHERE state='queued'
                UNION ALL SELECT due FROM jade_routine_schedules WHERE state='armed'
            )""").fetchone()
        return row[0]

    async def _run(self):
        while not self._closed:
            self._wake.clear()
            claimed = self._claim()
            if claimed is None:
                deadline = self._next_deadline()
                if deadline is None:
                    await self._wake.wait()
                else:
                    try:
                        await asyncio.wait_for(self._wake.wait(), max(.01, deadline - self.clock()))
                    except TimeoutError:
                        pass
                continue
            task = asyncio.create_task(self._step(claimed), name="jade-mission-step")
            self._current = (claimed[0], task)
            try:
                # A cancel before coroutine startup still has to settle the
                # durable claim; no blind replay after interrupted effects.
                try:
                    result, failure = await task
                except asyncio.CancelledError:
                    if asyncio.current_task().cancelling():
                        raise
                    result, failure = None, "interrupted"
                self._settle(claimed, result, failure)
            finally:
                self._current = None
            # Give conversation callbacks the event loop before next claim.
            await asyncio.sleep(0)


def diagnostic_plan(runtime, actions):
    """No user content, provider call, or private source file enters results."""
    async def orchestration(_context):
        return runtime.concurrency_status()

    async def capabilities(_context):
        return {"components": [{"id": x["id"], "status": x["status"]}
                               for x in actions.snapshot()]}

    async def local_state(_context):
        return {"body": actions.body.snapshot(), "source": "client_reported_or_unknown"}

    return MissionPlan("diagnostic", 1, (
        MissionStep("orchestration", orchestration),
        MissionStep("capabilities", capabilities),
        MissionStep("local_state", local_state),
    ), MissionLimits(8, 300, 0, 0))


def _memory_inventory(store):
    """Read-only aggregate on a private SQLite snapshot, with a CPU deadline.

    Never open the database by path, return text, identifiers, or mutate TTL.
    A timed-out or unavailable query is not reported as a successful audit.
    """
    from .memory_store import CONVERSATION_RETENTION_DAYS
    cutoff = time.monotonic() + 2.0
    now = datetime.now(timezone.utc)
    expiry = now.isoformat()
    recent = (now - timedelta(days=CONVERSATION_RETENTION_DAYS)).isoformat()
    try:
        with store.transaction() as db:
            db.execute("BEGIN")
            db.set_progress_handler(lambda: int(time.monotonic() >= cutoff), 1000)
            try:
                version = db.execute("PRAGMA user_version").fetchone()[0]
                turns = db.execute("""SELECT count(*) AS stored,
                    coalesce(sum(created_at>?),0) AS retained,
                    coalesce(sum(user_observed_at IS NOT NULL AND assistant_observed_at IS NOT NULL),0)
                    AS both_timestamps FROM conversation_turns""", (recent,)).fetchone()
                memory = db.execute("""SELECT
                    coalesce(sum(kind='ordinary'),0) AS ordinary_stored,
                    coalesce(sum(kind='ordinary' AND expires_at>?),0) AS ordinary_retained,
                    coalesce(sum(kind!='ordinary'),0) AS relation_core
                    FROM memories""", (expiry,)).fetchone()
                core = db.execute("SELECT count(*) FROM jade_self_core").fetchone()[0]
                return {"status": "ok", "schema_version": version, "observed_at": expiry,
                        "n1": {"stored": turns["stored"], "retained": turns["retained"],
                               "both_timestamps_present": turns["both_timestamps"]},
                        "n2": {"stored": memory["ordinary_stored"], "retained": memory["ordinary_retained"]},
                        "n3": {"person_bound": memory["relation_core"], "autobiography": core},
                        "scope": "aggregate_counts_only_not_integrity_or_recall_proof"}
            finally:
                db.set_progress_handler(None, 0)
    except (OSError, sqlite3.Error, RuntimeError, ValueError):
        return {"status": "indisponible", "reason": "aggregate_query_unavailable"}


def local_inventory_plan(store, source):
    """A useful portable report, independently runnable with no model or I/O outside local Git/SQLite."""
    async def memory(_context):
        return await asyncio.to_thread(_memory_inventory, store)

    async def code(_context):
        return await asyncio.to_thread(source.inventory_summary)

    return MissionPlan("bilan_local", 1, (
        MissionStep("memory_inventory", memory, timeout_seconds=15),
        MissionStep("code_inventory", code, timeout_seconds=15),
    ), MissionLimits(4, 60, 0, 0))
