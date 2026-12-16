"""Two explicit, zero-provider reports. The general scheduler stays dormant."""
from __future__ import annotations

import asyncio
from dataclasses import replace
import hashlib
import json
import logging
import re
import secrets
import sqlite3
import time

from .mission_engine import MissionEngine, diagnostic_plan, local_inventory_plan, _person
from .runtime_actions import _owner_key, _scope

LOG = logging.getLogger("jade.reports")
GUIDE = (
    "Sur demande du propriétaire, report_run avec target=diagnostic (composants, activité, corps) "
    "ou bilan_local (volumes mémoire N1/N2/N3 et inventaire Git autorisé), value vide, offset=0. "
    "report_read sans cible liste les derniers bilans, target=ID retourne les étapes confirmées. "
    "report_run target=ID et value=pause, resume ou cancel pour intervenir à sa demande. "
    "Pas de calendrier, d’action externe, de calcul IA ni de notification automatique. "
    "Un bilan en attente ne prouve rien. Vérifie chaque résultat et sa date, "
    "un inventaire ne prouve pas l’intégrité ni la qualité du rappel."
)
_NAMES = ("diagnostic", "bilan_local")
_ONLY = "plan IN ('report.diagnostic','report.bilan_local')"


class _ReportEngine(MissionEngine):
    """Reuse the existing bounds, owner checks, versions and durable checkpoints."""

    def __init__(self, runtime, actions):
        plans = (diagnostic_plan(runtime, actions), local_inventory_plan(actions.store, actions.source))
        super().__init__(actions.store, [replace(p, identifier="report." + p.identifier) for p in plans])
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(f"""UPDATE jade_missions SET state='paused', reason='restart_requires_resume',
                       inflight_token=NULL, stop_request=NULL, updated=?
                       WHERE {_ONLY} AND state IN ('running','queued')""", (self.clock(),))
            self._clean(db)

    def _clean(self, db):
        now = self.clock()
        db.execute(f"""UPDATE jade_missions SET state='failed', reason='deadline', updated=?
                   WHERE {_ONLY} AND state IN ('queued','paused') AND deadline<=?""", (now, now))
        db.execute(f"""DELETE FROM jade_missions WHERE {_ONLY}
                   AND state IN ('succeeded','failed','cancelled') AND updated<?""", (now - 90 * 86400,))

    def request(self, incoming, target, verb, request_id):
        key = _owner_key(incoming)
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            person = _person(db, key)
            if person is None or self._closed:
                return {"status": "refusé"}
            self._clean(db)
            if not verb and target in _NAMES:
                request = hashlib.sha256(json.dumps(
                    ["report", _scope(incoming, key), request_id, target]).encode()).hexdigest()
                outcome, identifier, state = self._enqueue(db, person, key, self.plans["report." + target], request)
                return {"status": outcome, "id": identifier, "state": state}
            if not re.fullmatch(r"[a-f0-9]{12}", target) or verb not in ("pause", "resume", "cancel"):
                return {"status": "refusé"}
            row = db.execute(f"SELECT * FROM jade_missions WHERE {_ONLY} AND owner_person=? AND id=?",
                             (person, target)).fetchone()
            if row is None:
                return {"status": "indisponible"}
            state = row["state"]
            if verb == "resume":
                if state != "paused" or row["fingerprint"] != self.plans[row["plan"]].fingerprint:
                    return {"status": "refusé", "state": state}
                db.execute("""UPDATE jade_missions SET state='queued', updated=?, reason=NULL,
                           actor_platform=?, actor_id=? WHERE id=?""", (self.clock(), *key, target))
                return {"status": "queued", "id": target, "state": "queued"}
            desired = "cancelled" if verb == "cancel" else "paused"
            if state == "running":
                if row["stop_request"] != "cancelled":
                    db.execute("UPDATE jade_missions SET stop_request=? WHERE id=?", (desired, target))
                return {"status": "stopping", "id": target, "state": state}
            if state in ("queued", "paused"):
                db.execute("UPDATE jade_missions SET state=?,updated=?,reason='owner_request' WHERE id=?",
                           (desired, self.clock(), target))
                state = desired
            return {"status": "ok", "id": target, "state": state}

    def still_queued(self, identifier):
        with self.store.transaction() as db:
            row = db.execute("SELECT state,deadline FROM jade_missions WHERE id=?", (identifier,)).fetchone()
            if row is not None and self.clock() >= row["deadline"]:
                self._clean(db)
                return False
            return row is not None and row["state"] == "queued"

    def read(self, incoming, identifier):
        with self.store.transaction() as db:
            # A paused job has no timer. Show expiry on the first consultation.
            self._clean(db)
            person = _person(db, _owner_key(incoming))
            if person is None:
                return {"status": "refusé"}
            if not identifier:
                rows = db.execute(f"""SELECT id,plan,state,updated,next_step,reason FROM jade_missions
                                  WHERE {_ONLY} AND owner_person=? ORDER BY created DESC,id DESC LIMIT 10""",
                                  (person,)).fetchall()
                return {"status": "ok", "reports": [dict(row) for row in rows]}
            if not db.execute(f"SELECT 1 FROM jade_missions WHERE {_ONLY} AND owner_person=? AND id=?",
                              (person, identifier)).fetchone():
                return {"status": "indisponible"}
        return self.observations(incoming, identifier)


class LocalReports:
    """Lazy on first use. No worker, timer or database query when idle."""

    guide = GUIDE

    def __init__(self, runtime, actions):
        self.runtime, self.actions = runtime, actions
        self._engine = None
        self._lock = asyncio.Lock()
        self._lane = asyncio.Lock()
        self._jobs = {}
        self._closed = False

    async def close(self):
        self._closed = True
        if self._engine:
            self._engine.begin_shutdown()
        if self._jobs:
            await asyncio.gather(*tuple(self._jobs.values()), return_exceptions=True)

    async def _run(self, identifier):
        engine = self._engine
        try:
            async with self._lane:
                next_check = 0.0
                while not self._closed:
                    if not self.runtime.queue.empty():
                        # Back off only while this particular report is wanted.
                        if time.monotonic() >= next_check:
                            async with self._lock:
                                if not await asyncio.to_thread(engine.still_queued, identifier):
                                    return
                            next_check = time.monotonic() + 1
                        await asyncio.sleep(.2)
                        continue
                    # Serialize the last claim with resume, so a pause/resume
                    # cannot lose its task just as the old one exits.
                    async with self._lock:
                        step = await asyncio.to_thread(engine._claim, report_id=identifier)
                        if step is None:
                            return
                    result, failure = await engine._step(step)
                    await asyncio.to_thread(engine._settle, step, result, failure)
                    await asyncio.sleep(0)
        except (OSError, sqlite3.Error, RuntimeError, ValueError):
            LOG.warning("Local report interrupted before checkpoint")
        finally:
            self._jobs.pop(identifier, None)

    async def call(self, incoming, operation, target="", value="", *, valid=lambda: True, request_id=""):
        if (self._closed or incoming.system_initiative or not valid()
                or operation not in ("report_read", "report_run")
                or (operation == "report_read" and value) or not self.actions._is_owner(incoming)):
            return {"status": "refusé"}
        async with self._lock:
            if self._engine is None:
                self._engine = await asyncio.to_thread(_ReportEngine, self.runtime, self.actions)
            if self._closed or not valid():
                return {"status": "annulé"}
            if operation == "report_read":
                return await asyncio.to_thread(self._engine.read, incoming, target)
            response = await asyncio.to_thread(self._engine.request, incoming, target, value,
                                               incoming.message_id or request_id or secrets.token_hex(16))
            identifier = response.get("id")
            if response["status"] != "queued" or not identifier or self._closed:
                return response
            if identifier not in self._jobs:
                self._jobs[identifier] = asyncio.create_task(self._run(identifier), name="jade-local-report")
            task = self._jobs[identifier]
        # A quick report can answer the current turn. Longer jobs survive it.
        await asyncio.wait({task}, timeout=.18)
        if not valid():
            return {"status": "annulé"}
        if task.done():
            return await asyncio.to_thread(self._engine.read, incoming, identifier)
        return response
