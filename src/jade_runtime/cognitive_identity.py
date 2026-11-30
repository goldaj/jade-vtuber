"""Private, provider-independent identity revisions.

The configured prompt is the trusted base persona; a LLM never owns or writes
this profile. All persistent state lives in the existing private memory database.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac

from .memory_time import known_timestamp, utc_now
from .provider_contracts import IdentityTransactions
from .autonomous_traits import active_traits, restore_trait, trait_context
from .cognitive_feedback import (create_feedback_schema, active_rules, render_rules, parse_feedback,
    apply_feedback, tool_feedback_request, write_feedback_from_tool, FeedbackResult,
    valid_rule_slot, valid_rule_value)

PROFILE_SCHEMA = 1
_MAX_PROMPT_BYTES = 1_048_576


def _digest(prompt: str) -> str:
    if (not isinstance(prompt, str) or not prompt.strip()
            or len(prompt.encode("utf-8")) > _MAX_PROMPT_BYTES):
        raise ValueError("invalid Jade identity profile")
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class IdentitySnapshot:
    profile_id: int
    prompt: str
    digest: str
    created_at: str
    parent_id: int | None = None
    rules: tuple = ()
    traits: tuple = ()

    @property
    def version(self) -> str:
        state = (hashlib.sha256(repr((self.rules, self.traits)).encode()).hexdigest()[:12]
                 if self.rules or self.traits else "")
        return f"{self.profile_id}-{self.digest[:16]}" + (f"-{state}" if state else "")

    @property
    def style_prompt(self) -> str:
        return render_rules(self.rules)

    @property
    def trait_context(self) -> str:
        return trait_context(self.traits)


def volatile_identity(prompt: str) -> IdentitySnapshot:
    return IdentitySnapshot(0, prompt, _digest(prompt), utc_now())


class CognitiveIdentity:
    """Trusted local composition root, not an action/tool available to a model.

    A profile change is activated only after an atomic transaction. An explicit
    local rollback survives restart while the configured source remains unchanged.
    Changing the configured prompt intentionally creates another revision.
    """

    def __init__(self, store: IdentityTransactions, configured_prompt: str):
        digest = _digest(configured_prompt)
        self.store = store
        with store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""
                CREATE TABLE IF NOT EXISTS cognitive_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    prompt TEXT NOT NULL, digest TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    parent_id INTEGER REFERENCES cognitive_profiles(id)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS cognitive_head (
                    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                    profile_id INTEGER NOT NULL REFERENCES cognitive_profiles(id),
                    source_digest TEXT NOT NULL
                )
            """)
            create_feedback_schema(db)
            head = db.execute("SELECT * FROM cognitive_head WHERE singleton=1").fetchone()
            if head is None or head["source_digest"] != digest:
                parent = head["profile_id"] if head else None
                profile = self._insert(db, configured_prompt, digest, parent)
                db.execute("""
                    INSERT INTO cognitive_head(singleton,profile_id,source_digest)
                    VALUES(1,?,?) ON CONFLICT(singleton) DO UPDATE SET
                    profile_id=excluded.profile_id,source_digest=excluded.source_digest
                """, (profile, digest))
            self._read(db)  # Reject corrupt active profiles before starting.

    @staticmethod
    def _insert(db, prompt, digest, parent):
        return db.execute("""
            INSERT INTO cognitive_profiles(prompt,digest,created_at,parent_id)
            VALUES(?,?,?,?)
        """, (prompt, digest, utc_now(), parent)).lastrowid

    @staticmethod
    def _read(db) -> IdentitySnapshot:
        row = db.execute("""
            SELECT p.* FROM cognitive_profiles p JOIN cognitive_head h
            ON h.profile_id=p.id WHERE h.singleton=1
        """).fetchone()
        if row is None or not hmac.compare_digest(_digest(row["prompt"]), row["digest"]):
            raise ValueError("active identity profile unavailable or corrupt")
        return IdentitySnapshot(row["id"], row["prompt"], row["digest"],
                                row["created_at"], row["parent_id"], active_rules(db), active_traits(db))

    def snapshot(self) -> IdentitySnapshot:
        with self.store.transaction() as db:
            db.execute("BEGIN")  # consistent profile, feedback and trait revision
            return self._read(db)

    def trait_history(self) -> list[dict]:
        with self.store.transaction() as db:
            return [dict(row) for row in db.execute("""
                SELECT id,topic_hash,polarity,core_id,ordinary_id,created_at
                FROM cognitive_trait_events ORDER BY id
            """)]

    def activate_trait(self, event_id: int) -> IdentitySnapshot:
        """Trusted local rollback only; never modify a Core or its source."""
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            restore_trait(db, event_id)
            return self._read(db)

    def feedback(self, incoming, *, valid=lambda: True):
        # Keep the optional deterministic command/fast path for old clients.
        request = parse_feedback(incoming.text)
        if request is None:
            return None
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            if not valid():
                return (FeedbackResult("Correction non appliquée : demande expirée."), None)
            result = apply_feedback(db, incoming, request)
            if not valid():
                raise TimeoutError("feedback turn expired")
            return (result, self._read(db).version if result and result.changed else None)

    def tool_feedback(self, incoming, operation, target, value, *, valid=lambda: True):
        """Apply the model's interpretation of the current verified owner request."""
        request = tool_feedback_request(operation, target, value)
        if request is None:
            return {"status": "refusé", "reason": "invalid_feedback_rule"}
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            result = write_feedback_from_tool(db, incoming, request, valid=valid)
            if not valid():
                raise TimeoutError("feedback turn expired")
            if result.get("status") in ("enregistré", "inchangé"):
                state = self._read(db)
                result["revision"] = state.version
                result["rules"] = [{"key": key, "scope": scope, "value": value}
                                   for _, key, scope, value in state.rules]
            return result

    def feedback_history(self, target="", offset=0):
        """Public behavioral revision history without actor identities or prompts."""
        if type(offset) is not int or not 0 <= offset < 10000:
            return {"status": "refusé"}
        params = ()
        where = ""
        if target:
            parts = target.split(".")
            if len(parts) != 2 or not valid_rule_slot(*parts):
                return {"status": "refusé", "reason": "invalid_feedback_rule"}
            where = "WHERE rule_key=? AND scope=?"
            params = tuple(parts)
        with self.store.transaction() as db:
            rows = db.execute("""SELECT id,rule_key,scope,value,operation,created_at
                FROM cognitive_rules """ + where + " ORDER BY id DESC LIMIT 21 OFFSET ?",
                (*params, offset)).fetchall()
        items = []
        for row in rows[:20]:
            if not valid_rule_slot(row["rule_key"], row["scope"]):
                continue
            value = row["value"]
            if value is not None and not valid_rule_value(row["rule_key"], value):
                value = "[contenu non disponible]"
            items.append({"id": row["id"], "target": row["rule_key"] + "." + row["scope"],
                          "value": value, "operation": row["operation"],
                          "created_at": row["created_at"]})
        return {"status": "ok", "items": items,
                "next_offset": offset + 20 if len(rows) > 20 else None}

    def history(self) -> list[dict]:
        """Metadata only; do not disclose the prompt in operational logs."""
        with self.store.transaction() as db:
            return [dict(row) for row in db.execute("""
                SELECT id,digest,created_at,parent_id FROM cognitive_profiles ORDER BY id
            """)]

    def activate_profile(self, profile_id: int) -> IdentitySnapshot:
        """Explicit local rollback, never called from a model or transport."""
        if type(profile_id) is not int or profile_id < 1:
            raise ValueError("invalid identity revision")
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT id FROM cognitive_profiles WHERE id=?",
                             (profile_id,)).fetchone()
            if row is None:
                raise ValueError("unknown identity revision")
            db.execute("UPDATE cognitive_head SET profile_id=? WHERE singleton=1",
                       (profile_id,))
            return self._read(db)

    def export_profile(self) -> dict:
        """Local private payload; do not send to a channel, log or public repo."""
        current = self.snapshot()
        return {"schema": PROFILE_SCHEMA, "prompt": current.prompt,
                "digest": current.digest, "created_at": current.created_at}

    def import_profile(self, payload: dict) -> IdentitySnapshot:
        """Explicit local import; validate everything before activation.

        Full cognitive state and N1/N2/N3 are included in the existing private
        SQLite memory_transfer archive. This payload only transfers the base persona.
        """
        if (not isinstance(payload, dict)
                or set(payload) != {"schema", "prompt", "digest", "created_at"}
                or type(payload["schema"]) is not int or payload["schema"] != PROFILE_SCHEMA
                or not isinstance(payload["digest"], str)
                or known_timestamp(payload["created_at"]) is None):
            raise ValueError("unsupported identity profile")
        digest = _digest(payload["prompt"])
        if not hmac.compare_digest(digest, payload["digest"]):
            raise ValueError("identity integrity mismatch")
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            current = self._read(db)
            if current.digest == digest:
                return current
            ident = self._insert(db, payload["prompt"], digest, current.profile_id)
            db.execute("UPDATE cognitive_head SET profile_id=? WHERE singleton=1", (ident,))
            return self._read(db)
