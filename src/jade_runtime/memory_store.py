"""Portable local SQLite memory for Jade (no cloud dependency).

Retrieval is deliberately global across all speakers and channels. Trusted
transport IDs remain attached to memories so the assistant can attribute them
correctly, while writes/deletions keep their existing identity checks.
Core memories have no TTL; level-1 and level-2 retain their existing TTLs.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
import re
import secrets
import sqlite3
import uuid

from .session_logging import event
from .memory_time import known_timestamp, history_entry
from .autonomous_traits import create_traits_schema, observe_trait
from .memory_facts import (create_preference_schema, create_claim_schema, index_memory_claims,
                           annotate_indexed_search)

SCHEMA_VERSION = 9
CONVERSATION_RETENTION_DAYS = 7
CONVERSATION_RELOAD_HOURS = 24
ORDINARY_RETENTION_DAYS = 365
KINDS = frozenset(("ordinary", "core_self", "core_relationship"))
_ID = re.compile(r"^[1-9][0-9]{0,24}$")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def identity_of(message) -> tuple[str, str] | None:
    """Resolve verified identities, excluding synthetic events spoken by Jade."""
    if getattr(message, "system_initiative", False):
        return None
    if message.platform == "discord_voice":
        value = getattr(message, "speaker_id", None)
        return ("discord", str(value)) if type(value) is int and value > 0 else None
    if message.platform in ("microphone", "mobile"):
        # Local hardware and the authenticated, owner-only mobile gateway map
        # to ONE Goldaj profile. Both transport origins are assigned by trusted
        # connectors, not by a caller's nickname or spoken self-introduction.
        # Mobile must be gated by Tailscale owner identity + private Bearer
        # before constructing Incoming(platform="mobile").
        return ("microphone", "goldaj")
    if message.platform in ("discord", "twitch"):
        value = getattr(message, "account_id", "")
        if isinstance(value, str) and _ID.fullmatch(value):
            return (message.platform, value)
    return None


def _validate_key(key: tuple[str, str]) -> None:
    if (not isinstance(key, tuple) or len(key) != 2
            or not isinstance(key[1], str)
            or not ((key[0] in ("discord", "twitch") and _ID.fullmatch(key[1]))
                    or key == ("microphone", "goldaj"))):
        raise ValueError("trusted transport account ID required")


# SQLite's built-in lower() only folds ASCII. Expand letters inside a
# parameterized GLOB, using word tokens only, so the SQL shortlist matches
# the accent-folded French ranker. No Python callback per stored transcript.
_FRENCH_GLOB = {char: "[" + group + "]"
                for group in ("aàâäáÀÂÄÁ", "eéèêëÉÈÊË", "iîïíÎÏÍ", "oôöóÔÖÓ",
                              "uùûüúÙÛÜÚ", "cçÇ", "yÿŸ")
                for char in group}


def _term_pattern(word):
    return "*" + "".join(_FRENCH_GLOB.get(c, c) for c in word) + "*"


def _fingerprint(text: str) -> str:
    return hashlib.sha256(" ".join(text.strip().casefold().split()).encode("utf-8")).hexdigest()


def _execute_schema(db, script: str) -> None:
    """Execute complete SQL statements without executescript's implicit commit.

    The schema is trusted static SQL; complete_statement handles trigger bodies.
    Caller holds the migration transaction, including version inspection.
    """
    statement = ""
    for line in script.splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            db.execute(statement)
            statement = ""
    if statement.strip():
        raise ValueError("incomplete Jade memory schema statement")


@dataclass(frozen=True)
class RecordedTurn:
    source_platform: str
    message_id: str
    user_content: str
    assistant_content: str
    source_author_name: str = ""
    user_observed_at: str | None = None
    assistant_observed_at: str | None = None


class MemoryStore:
    """One SQLite database, short-lived connections; no network or extra service."""

    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser()
        if (not self.path.is_absolute() or self.path.is_symlink()
                or not self.path.name.endswith(".sqlite3")):
            raise ValueError("use an absolute private .sqlite3 path")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            # Serialize version inspection with every schema/data migration.
            # executescript would implicitly commit before later ALTERs.
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1, 2, 3, 4, 5, 6, 7, 8, SCHEMA_VERSION):
                raise RuntimeError("unsupported Jade memory schema; migrate before starting")
            _execute_schema(db, """
                CREATE TABLE IF NOT EXISTS persons (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS identities (
                    platform TEXT NOT NULL,
                    account_id TEXT NOT NULL,
                    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
                    PRIMARY KEY(platform, account_id)
                );
                CREATE INDEX IF NOT EXISTS idx_identity_person ON identities(person_id);
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL CHECK(kind IN ('ordinary','core_self','core_relationship')),
                    scope TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    significance TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    source_platform TEXT NOT NULL,
                    source_account_id TEXT NOT NULL,
                    source_message_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT,
                    UNIQUE(person_id,kind,scope,source_platform,source_account_id,fingerprint),
                    CHECK ((kind='ordinary' AND expires_at IS NOT NULL)
                        OR (kind!='ordinary' AND expires_at IS NULL))
                );
                CREATE INDEX IF NOT EXISTS idx_memory_owner
                    ON memories(person_id,scope,kind,created_at);
                CREATE TABLE IF NOT EXISTS link_challenges (
                    token_hash TEXT PRIMARY KEY,
                    platform TEXT NOT NULL,
                    account_id TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                );
                -- Separate autobiography from person-bound relationship memories.
                -- Global timeline. visibility='owner_only' is a legacy
                -- archival value; it is not a global-recall authorization gate.
                CREATE TABLE IF NOT EXISTS jade_self_core (
                    id TEXT PRIMARY KEY,
                    summary TEXT NOT NULL,
                    significance TEXT NOT NULL,
                    fingerprint TEXT NOT NULL UNIQUE,
                    source_platform TEXT NOT NULL,
                    source_account_id TEXT NOT NULL,
                    source_message_id TEXT NOT NULL,
                    source_scope TEXT NOT NULL DEFAULT 'legacy_private',
                    created_at TEXT NOT NULL,
                    visibility TEXT NOT NULL DEFAULT 'owner_only'
                        CHECK(visibility='owner_only')
                );
                CREATE INDEX IF NOT EXISTS idx_jade_self_core_recency
                    ON jade_self_core(created_at DESC);
                -- A global self Core may be remembered in several independent
                -- rooms. Grant each authenticated source its own read scope
                -- without duplicating the global autobiographical fact.
                CREATE TABLE IF NOT EXISTS jade_self_core_access (
                    memory_id TEXT NOT NULL REFERENCES jade_self_core(id) ON DELETE CASCADE,
                    source_platform TEXT NOT NULL,
                    source_account_id TEXT NOT NULL,
                    source_scope TEXT NOT NULL,
                    PRIMARY KEY(memory_id,source_platform,source_account_id,source_scope)
                );
                CREATE INDEX IF NOT EXISTS idx_jade_self_core_access_source
                    ON jade_self_core_access(source_platform,source_account_id,source_scope);
                -- Complete, non-summarized dialogue turns, strictly opt-in per verified identity.
                CREATE TABLE IF NOT EXISTS conversation_turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    person_id TEXT NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
                    scope TEXT NOT NULL,
                    source_platform TEXT NOT NULL,
                    source_message_id TEXT,
                    source_account_id TEXT NOT NULL DEFAULT '',
                    source_author_name TEXT NOT NULL DEFAULT '',
                    user_content TEXT NOT NULL,
                    assistant_content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(person_id,scope,source_platform,source_message_id)
                );
                CREATE INDEX IF NOT EXISTS idx_conversation_turns_scope
                    ON conversation_turns(person_id,scope,id DESC);
                CREATE INDEX IF NOT EXISTS idx_conversation_turns_recent
                    ON conversation_turns(person_id,scope,created_at,id);
                CREATE TABLE IF NOT EXISTS memory_revision (
                    id INTEGER PRIMARY KEY CHECK(id=1),
                    value INTEGER NOT NULL DEFAULT 0
                );
                INSERT OR IGNORE INTO memory_revision(id,value) VALUES(1,0);
                CREATE TRIGGER IF NOT EXISTS revision_memory_insert AFTER INSERT ON memories
                BEGIN UPDATE memory_revision SET value=value+1 WHERE id=1; END;
                CREATE TRIGGER IF NOT EXISTS revision_memory_update AFTER UPDATE ON memories
                BEGIN UPDATE memory_revision SET value=value+1 WHERE id=1; END;
                CREATE TRIGGER IF NOT EXISTS revision_memory_delete AFTER DELETE ON memories
                BEGIN UPDATE memory_revision SET value=value+1 WHERE id=1; END;
                CREATE TRIGGER IF NOT EXISTS revision_identity_insert AFTER INSERT ON identities
                BEGIN UPDATE memory_revision SET value=value+1 WHERE id=1; END;
                CREATE TRIGGER IF NOT EXISTS revision_identity_update AFTER UPDATE ON identities
                BEGIN UPDATE memory_revision SET value=value+1 WHERE id=1; END;
                CREATE TRIGGER IF NOT EXISTS revision_identity_delete AFTER DELETE ON identities
                BEGIN UPDATE memory_revision SET value=value+1 WHERE id=1; END;
                CREATE TRIGGER IF NOT EXISTS revision_self_insert AFTER INSERT ON jade_self_core
                BEGIN UPDATE memory_revision SET value=value+1 WHERE id=1; END;
                CREATE TRIGGER IF NOT EXISTS revision_self_delete AFTER DELETE ON jade_self_core
                BEGIN UPDATE memory_revision SET value=value+1 WHERE id=1; END;
            """)
            if version < 4:
                # One-time v4 migration: extend existing ordinary memories from
                # their ORIGINAL creation timestamp, never from migration day.
                # Core rows are left untouched with NULL expiration.
                rows = db.execute(
                    "SELECT id,created_at FROM memories WHERE kind='ordinary'"
                ).fetchall()
                updates = []
                for row in rows:
                    created = datetime.fromisoformat(row["created_at"])
                    if created.tzinfo is None:
                        created = created.replace(tzinfo=timezone.utc)
                    updates.append((
                        (created + timedelta(days=ORDINARY_RETENTION_DAYS)).isoformat(),
                        row["id"],
                    ))
                db.executemany(
                    "UPDATE memories SET expires_at=? WHERE id=?", updates)
            if version < 5:
                # Retire obsolete opt-out state without touching saved memories.
                db.execute("DROP TABLE IF EXISTS memory_auto_enrollment_blocks")
            if version < 6:
                # Legacy autobiography has no reliable originating channel.
                # Keep it private; never infer a public scope from speaker ID.
                columns = {row["name"] for row in db.execute(
                    "PRAGMA table_info(jade_self_core)").fetchall()}
                if "source_scope" not in columns:
                    db.execute("ALTER TABLE jade_self_core "
                               "ADD COLUMN source_scope TEXT NOT NULL "
                               "DEFAULT 'legacy_private'")
            if version < 7:
                # Backfill every existing Core's actual origin. A v5 legacy
                # entry has legacy_private scope and stays out of public chat.
                db.execute("""
                    INSERT OR IGNORE INTO jade_self_core_access
                    (memory_id,source_platform,source_account_id,source_scope)
                    SELECT id,source_platform,source_account_id,source_scope
                    FROM jade_self_core
                """)
            if version < 8:
                # Preserve the actual sender on every new conversation turn.
                # Old rows cannot reliably reconstruct their sender account.
                columns = {row["name"] for row in db.execute(
                    "PRAGMA table_info(conversation_turns)").fetchall()}
                if "source_account_id" not in columns:
                    db.execute("ALTER TABLE conversation_turns "
                               "ADD COLUMN source_account_id TEXT NOT NULL DEFAULT ''")
                if "source_author_name" not in columns:
                    db.execute("ALTER TABLE conversation_turns "
                               "ADD COLUMN source_author_name TEXT NOT NULL DEFAULT ''")
            if version < 9:
                # The old created_at is persistence time, not evidence of speech time.
                columns = {row["name"] for row in db.execute(
                    "PRAGMA table_info(conversation_turns)").fetchall()}
                for name in ("user_observed_at", "assistant_observed_at"):
                    if name not in columns:
                        db.execute(f"ALTER TABLE conversation_turns ADD COLUMN {name} TEXT")
            create_traits_schema(db)
            create_preference_schema(db)
            create_claim_schema(db)
            from .recall_signals import RecallLedger, create_signal_schema
            create_signal_schema(db)
            self.recall_ledger = RecallLedger(self, CONVERSATION_RETENTION_DAYS)
            # Match the existing canonical string ordering, including ties.
            # No change to global access, term matching, TTL or pagination.
            db.execute("""CREATE INDEX IF NOT EXISTS idx_conversation_global_recent
                ON conversation_turns(created_at DESC, ('turn:' || CAST(id AS TEXT)) DESC)""")
            db.execute("""CREATE INDEX IF NOT EXISTS idx_memories_global_recent
                ON memories(created_at DESC,id DESC)""")
            db.execute("""CREATE INDEX IF NOT EXISTS idx_self_core_global_recent
                ON jade_self_core(created_at DESC,id DESC)""")
            for table in ("conversation_turns", "memories", "jade_self_core"):
                db.execute(f"""CREATE INDEX IF NOT EXISTS idx_{table}_origin
                    ON {table}(source_message_id,source_account_id,source_platform)""")
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
        # Purge expired rows on open, including DBs created before this policy.
        self.prune_expired()

    @contextmanager
    def _db(self):
        db = sqlite3.connect(str(self.path), timeout=5)
        # The trace callback is never allowed to emit SQL or bound values.
        # SQLite expands parameters in trace strings, including private data.
        mutations = []
        write_pattern = re.compile(
            r"^\s*(INSERT(?:\s+OR\s+\w+)?\s+INTO|REPLACE\s+INTO|"
            r"UPDATE(?:\s+OR\s+\w+)?|DELETE\s+FROM)\s+([A-Za-z_]\w*)",
            re.I,
        )

        def trace(statement):
            match = write_pattern.match(statement)
            if match:
                mutations.append({
                    "operation": match.group(1).split()[0].upper(),
                    "table": match.group(2),
                })

        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA busy_timeout=5000")
            db.set_trace_callback(trace)
            try:
                with db:
                    yield db
            except BaseException:
                if mutations:
                    event("sqlite_rollback", database="jade_memory",
                          statements=mutations)
                raise
            else:
                if mutations:
                    event("sqlite_commit", database="jade_memory",
                          statements=mutations, changed_rows=db.total_changes)
                    if db.total_changes and any(m["table"] in (
                            "memories", "jade_self_core", "conversation_turns") for m in mutations):
                        self.recall_ledger.changed()
        finally:
            db.close()

    def transaction(self):
        """Trusted local SQLite transaction for cognitive/identity repositories.

        Preserve row factory, foreign keys, rollback, private audit and close.
        Never expose the transaction to LLM tool arguments or a transport.
        """
        return self._db()

    def account(self, key: tuple[str, str]) -> str | None:
        _validate_key(key)
        with self._db() as db:
            row = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone()
        return row["person_id"] if row else None

    def is_goldaj(self, key: tuple[str, str]) -> bool:
        """True for Goldaj's verified owner identity, including linked accounts.

        A nickname, user-supplied author or merely similar account ID never
        gives authority. The trusted account must actually be linked to the
        private mobile/microphone owner's person in SQLite.
        """
        _validate_key(key)
        with self._db() as db:
            row = db.execute("""
                SELECT 1 FROM identities AS actor
                JOIN identities AS owner ON owner.person_id = actor.person_id
                WHERE actor.platform=? AND actor.account_id=?
                  AND owner.platform='microphone' AND owner.account_id='goldaj'
                LIMIT 1
            """, key).fetchone()
        return row is not None

    def owner_linked_accounts(self) -> dict[str, int]:
        """Report shared profiles to the owner's phone without disclosing account IDs."""
        with self._db() as db:
            rows = db.execute("""
                SELECT actor.platform, COUNT(*) AS total FROM identities AS actor
                JOIN identities AS owner ON owner.person_id = actor.person_id
                WHERE owner.platform='microphone' AND owner.account_id='goldaj'
                  AND actor.platform IN ('discord', 'twitch')
                GROUP BY actor.platform
            """)
            return {"discord": 0, "twitch": 0, **{r["platform"]: r["total"] for r in rows}}

    def auto_enable(self, key: tuple[str, str]) -> bool:
        """Enroll verified Discord users without an opt-out registry."""
        _validate_key(key)
        if key[0] != "discord":
            return False
        with self._db() as db:
            # Pin identity/consent and the mutation in one write transaction.
            db.execute("BEGIN IMMEDIATE")
            if db.execute(
                "SELECT 1 FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone():
                return True
            person = uuid.uuid4().hex
            db.execute("INSERT INTO persons(id,created_at) VALUES (?,?)",
                       (person, _now().isoformat()))
            db.execute("INSERT INTO identities(platform,account_id,person_id) VALUES (?,?,?)",
                       (*key, person))
            return True

    def enable(self, key: tuple[str, str]) -> str:
        """Explicit activation for authenticated accounts."""
        _validate_key(key)
        with self._db() as db:
            # Pin identity/consent and the mutation in one write transaction.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone()
            if row:
                return row["person_id"]
            person = uuid.uuid4().hex
            db.execute("INSERT INTO persons(id,created_at) VALUES (?,?)",
                       (person, _now().isoformat()))
            db.execute("INSERT INTO identities(platform,account_id,person_id) VALUES (?,?,?)",
                       (*key, person))
            return person

    def put(self, key: tuple[str, str], *, kind: str, scope: str, summary: str,
            significance: str = "", message_id: str = "", ordinary_days: int = ORDINARY_RETENTION_DAYS,
            expected_person_id: str | None = None,
            trait_reply: str | None = None) -> bool:
        """No consent -> no write; Core always has an SQL-enforced NULL TTL."""
        _validate_key(key)
        if (kind not in KINDS or not isinstance(scope, str)
                or not (scope == "person" or
                        (scope.startswith(("discord:", "discord_voice:", "twitch:"))
                         and 1 <= len(scope) <= 128))
                or type(ordinary_days) is not int or not 1 <= ordinary_days <= 365):
            raise ValueError("invalid memory scope or retention")
        if (not isinstance(summary, str) or not summary.strip()
                or len(summary) > 400 or not isinstance(significance, str)
                or len(significance) > 280):
            raise ValueError("invalid memory contents")
        when = _now()
        expires = (when + timedelta(days=ordinary_days)).isoformat() if kind == "ordinary" else None
        with self._db() as db:
            # Pin identity/consent and the mutation in one write transaction.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone()
            if not row or (expected_person_id is not None
                           and row["person_id"] != expected_person_id):
                return False
            memory_id = uuid.uuid4().hex
            result = db.execute("""
                INSERT OR IGNORE INTO memories(
                    id,person_id,kind,scope,summary,significance,fingerprint,
                    source_platform,source_account_id,source_message_id,created_at,expires_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    memory_id, row["person_id"], kind, scope,
                    summary.strip(), significance.strip(), _fingerprint(summary),
                    key[0], key[1], message_id[:128], when.isoformat(), expires,
                ))
            if result.rowcount > 0:
                index_memory_claims(db, summary.strip(), memory_id)
            if result.rowcount > 0 and kind == "ordinary" and trait_reply is not None:
                observe_trait(db, summary, memory_id, core=False, created_at=when.isoformat(),
                              reply=trait_reply)
            return result.rowcount > 0

    def put_requested_ordinary(self, key: tuple[str, str], *, scope: str,
                               summary: str, message_id: str = "",
                               expected_person_id: str | None = None,
                               ordinary_days: int = ORDINARY_RETENTION_DAYS) -> str:
        """Persist Goldaj's authenticated mandatory L2 request, never Core.

        Authorization, consent, identity, duplicate check and insertion are
        atomic. External users can only suggest memories to Jade's LLM.
        Returns created/already_exists/inactive after the transaction commits.
        """
        _validate_key(key)
        if (not isinstance(scope, str)
                or not (scope == "person" or
                        (scope.startswith(("discord:", "discord_voice:", "twitch:"))
                         and 1 <= len(scope) <= 128))
                or not isinstance(summary, str) or not 1 <= len(summary.strip()) <= 400
                or not isinstance(message_id, str)
                or type(ordinary_days) is not int or not 1 <= ordinary_days <= 365):
            raise ValueError("invalid ordinary memory request")
        summary = summary.strip()
        fingerprint = _fingerprint(summary)
        when = _now()
        expires = (when + timedelta(days=ordinary_days)).isoformat()
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            person = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone()
            if person is None or (expected_person_id is not None
                                  and person["person_id"] != expected_person_id):
                return "inactive"
            # Recheck Goldaj's owner identity in the *same transaction* as the
            # insert. A concurrent unlink must never turn a former owner-linked
            # speaker into somebody allowed to force an L2 memory.
            owner = db.execute("""
                SELECT 1 FROM identities
                WHERE platform='microphone' AND account_id='goldaj'
                  AND person_id=?
            """, (person["person_id"],)).fetchone()
            if owner is None:
                return "inactive"
            if db.execute("""
                SELECT 1 FROM memories
                WHERE person_id=? AND kind='ordinary' AND scope=? AND fingerprint=?
            """, (person["person_id"], scope, fingerprint)).fetchone():
                return "already_exists"
            memory_id = uuid.uuid4().hex
            db.execute("""
                INSERT INTO memories
                (id,person_id,kind,scope,summary,significance,fingerprint,
                 source_platform,source_account_id,source_message_id,
                 created_at,expires_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, (memory_id, person["person_id"], "ordinary", scope,
                  summary, "Souvenir conservé à la demande explicite de l'interlocuteur.",
                  fingerprint, *key, message_id[:128], when.isoformat(), expires))
            index_memory_claims(db, summary, memory_id)
            return "created"

    def put_self_core(self, key: tuple[str, str], *, summary: str,
                      significance: str = "", message_id: str = "",
                      scope: str = "person",
                      expected_person_id: str | None = None) -> bool:
        """Jade's own lasting episodes in the global autobiographical timeline.

        Jade may choose her own autobiographical Core from any trusted
        enrolled speaker. Nobody may mandate one. The pinned verified profile
        is rechecked atomically; public recall never crosses speaker identities.
        No TTL or automatic retention purge. Global recall may include these
        episodes in conversations with any speaker.
        """
        _validate_key(key)
        if (not isinstance(summary, str) or not 1 <= len(summary.strip()) <= 400
                or not isinstance(significance, str) or len(significance) > 280
                or not isinstance(message_id, str)
                or not isinstance(scope, str)
                or not (scope == "person"
                        or (scope.startswith(("discord:", "twitch:"))
                            and 1 <= len(scope) <= 128))):
            raise ValueError("invalid Jade autobiography")
        with self._db() as db:
            # The trusted speaker's profile must still exist when the write
            # commits. Jade's own autobiography is chosen by her model, not
            # an owner privilege that ordinary Discord conversations lack.
            db.execute("BEGIN IMMEDIATE")
            profile = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?",
                key).fetchone()
            if not profile or (expected_person_id is not None
                               and profile["person_id"] != expected_person_id):
                return False
            written = db.execute("""
                INSERT OR IGNORE INTO jade_self_core
                (id,summary,significance,fingerprint,source_platform,
                 source_account_id,source_message_id,source_scope,created_at,visibility)
                VALUES (?,?,?,?,?,?,?,?,?, 'owner_only')
                """, (uuid.uuid4().hex, summary.strip(), significance.strip(),
                      _fingerprint(summary), key[0], key[1], message_id[:128],
                      scope, _now().isoformat()))
            remembered = db.execute(
                "SELECT id,created_at FROM jade_self_core WHERE fingerprint=?",
                (_fingerprint(summary),)).fetchone()
            if remembered is not None:
                db.execute("""
                    INSERT OR IGNORE INTO jade_self_core_access
                    (memory_id,source_platform,source_account_id,source_scope)
                    VALUES (?,?,?,?)
                """, (remembered["id"], key[0], key[1], scope))
            if written.rowcount > 0 and remembered is not None:
                index_memory_claims(db, summary.strip(), remembered["id"], self_core=True)
                observe_trait(db, summary, remembered["id"], core=True,
                              created_at=remembered["created_at"])
            return written.rowcount > 0

    def recall_self_core(self, key: tuple[str, str], *, limit: int = 6) -> list[dict]:
        """Legacy owner-scoped listing API. Jade's agent uses search_global()."""
        _validate_key(key)
        if not 1 <= limit <= 20:
            raise ValueError("invalid autobiography recall limit")
        if key != ("microphone", "goldaj"):
            return []
        with self._db() as db:
            if not db.execute(
                    "SELECT 1 FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone():
                return []
            rows = db.execute("""
                SELECT id,summary,significance,created_at,visibility
                FROM jade_self_core WHERE visibility='owner_only'
                ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
        return [dict(row) for row in rows]

    def delete_self_core(self, key: tuple[str, str], memory_id: str) -> bool:
        """Owner-selected erasure of one autobiographical Core Memory."""
        _validate_key(key)
        if key != ("microphone", "goldaj"):
            return False
        if not isinstance(memory_id, str) or not re.fullmatch(r"[0-9a-f]{32}", memory_id):
            raise ValueError("invalid autobiographical memory identifier")
        with self._db() as db:
            # Pin identity/consent and the mutation in one write transaction.
            db.execute("BEGIN IMMEDIATE")
            if not db.execute(
                    "SELECT 1 FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone():
                return False
            deleted = db.execute("""
                DELETE FROM jade_self_core WHERE id=? AND visibility='owner_only'""",
                (memory_id,))
            return deleted.rowcount > 0

    def live_recent_ids(self, key: tuple[str, str], since: str) -> list[str]:
        """Bounded recent anchors. Resolve their content again at each Live delegation."""
        with self._db() as db:
            db.execute("BEGIN")
            identity = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", key).fetchone()
            if identity is None:
                return []
            person = identity["person_id"]
            return [r["id"] for r in db.execute("""
                SELECT id FROM (
                    SELECT id, created_at FROM memories WHERE person_id=? AND created_at>=?
                        AND (expires_at IS NULL OR expires_at>?)
                    UNION ALL
                    SELECT c.id, c.created_at FROM jade_self_core c WHERE c.created_at>=?
                        AND EXISTS (SELECT 1 FROM jade_self_core_access a
                            JOIN identities i ON i.platform=a.source_platform
                                AND i.account_id=a.source_account_id
                            WHERE a.memory_id=c.id AND i.person_id=?)
                    UNION ALL
                    SELECT 'turn:' || id, created_at FROM conversation_turns
                        WHERE person_id=? AND created_at>=?
                ) ORDER BY created_at DESC, id DESC LIMIT 6
                """, (person, since, _now().isoformat(), since, person, person, since))]

    def revision(self) -> int:
        """Atomic invalidation stamp shared by all Jade processes/connections."""
        with self._db() as db:
            return int(db.execute(
                "SELECT value FROM memory_revision WHERE id=1").fetchone()[0])

    def recall_candidates(self, key: tuple[str, str], scope: str, *,
                          linked: bool = False, limit: int = 512) -> list[dict]:
        """Bounded candidates filtered by verified person and scope *in SQLite*.

        Cross-scope recall requires at least two transport-linked identities
        and is for PRIVATE consumers only; the caller owns the private check.
        A public channel must never set linked=True.
        """
        _validate_key(key)
        if (not isinstance(scope, str) or not 1 <= len(scope) <= 256
                or type(linked) is not bool or not 1 <= limit <= 512):
            raise ValueError("invalid scoped memory retrieval")
        with self._db() as db:
            row = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?",
                key).fetchone()
            if row is None:
                return []
            person = row["person_id"]
            if linked:
                count = db.execute(
                    "SELECT COUNT(*) FROM identities WHERE person_id=?", (person,)
                ).fetchone()[0]
                if count < 2:
                    return []
            sql = """
                SELECT kind,scope,summary,significance,created_at,expires_at,source_platform
                FROM memories WHERE person_id=? AND scope""" + (
                "<>?" if linked else "=?") + """
                  AND (expires_at IS NULL OR expires_at>?)
                ORDER BY created_at DESC LIMIT ?
            """
            rows = db.execute(sql, (person, scope, _now().isoformat(), limit)).fetchall()
        return [dict(x) for x in rows]

    def reindex_claims_batch(self, *, source="memories", after="", limit=100):
        """Explicit offline maintenance: index retained summaries, no canonical writes.

        Iterate by primary key, not OFFSET. Caller owns the checkpoint; retry
        is idempotent and existing new writes are already indexed. Never called
        by startup, dialogue, a model tool or an autonomous mission.
        """
        if (source not in ("memories", "jade_self_core")
                or not isinstance(after, str) or (after and not re.fullmatch(r"[a-f0-9]{32}", after))
                or type(limit) is not int or not 1 <= limit <= 500):
            raise ValueError("invalid derived memory maintenance batch")
        core = source == "jade_self_core"
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            condition = "" if core else " AND (expires_at IS NULL OR expires_at>?)"
            parameters = (after, limit + 1) if core else (after, _now().isoformat(), limit + 1)
            rows = db.execute(f"SELECT id,summary FROM {source} WHERE id>?" + condition +
                              " ORDER BY id LIMIT ?", parameters).fetchall()
            for row in rows[:limit]:
                index_memory_claims(db, row["summary"], row["id"], self_core=core)
            return {"source": source, "scanned": min(len(rows), limit),
                    "next_after": rows[limit - 1]["id"] if len(rows) > limit else None}

    def search_structured_global(self, **kwargs) -> dict:
        """Explicit recall with bounded indexed history; no new model request."""
        return self.search_global(**kwargs, include_preference_history=True)

    def same_source_memories(self, seed):
        """Find paraphrases of the same exchange even with no shared words."""
        message = seed.get("source_message_id")
        account = seed.get("source_account_id")
        if not message or not account:
            return []
        platform = seed.get("source_platform")
        variants = {"discord": ("discord", "discord_voice"), "microphone": ("microphone", "mobile")}
        group = {"discord_voice": "discord", "mobile": "microphone"}.get(platform, platform)
        channels = variants.get(group, (group, group))
        return self.search_global(
            limit=6, include_source_message_id=True,
            _origin=(message, account, *channels, seed["scope"]))["items"]

    def search_global(self, *, query: str = "", level: str = "all",
                      kind: str = "all", cursor: int = 0, limit: int = 10,
                      include_source_message_id: bool = False,
                      include_preference_history: bool = False, _context_ids=None, _origin=None) -> dict:
        """Search ALL retained memories, without identity, room or audience gates.

        Every stored level is accessible from every platform. Page size controls
        the model's token budget, not the depth of the searchable database.
        Provenance accompanies every result to avoid confusing interlocutors.
        """
        if (not isinstance(query, str) or len(query) > 120
                or level not in ("all", "1", "2", "3")
                or kind not in ("all", "conversation", "ordinary",
                                "core_self", "core_relationship")
                or type(cursor) is not int or cursor < 0
                or type(limit) is not int or not 1 <= limit <= 15):
            raise ValueError("invalid global memory query")

        # Exclude common speech fillers so "quelle est ma date de naissance"
        # does not return every conversation containing "de" or "ma".
        stop = {
            "de", "du", "des", "la", "le", "les", "ma", "mon", "mes",
            "ton", "ta", "tes", "un", "une", "tu", "vous", "nous",
            "je", "jai", "est", "que", "qui", "quoi", "quel", "quelle",
            "quand", "comment", "avec", "dans", "pour", "sur",
            "me", "te", "en", "aux", "au", "a", "as", "ai", "ce",
            "cette", "ces", "ses", "elle", "il", "peux", "peut",
        }
        raw_terms = [word for word in re.findall(r"\w+", query.casefold())
                     if len(word) >= 2 and word not in stop][:8]
        synonyms = {
            "anniversaire": ("naissance", "née", "né"),
            "naissance": ("anniversaire", "née", "né"),
            "née": ("naissance", "anniversaire"),
            "né": ("naissance", "anniversaire"),
            "age": ("naissance", "anniversaire"),
            "âge": ("naissance", "anniversaire"),
        }
        terms = list(dict.fromkeys(
            word for original in raw_terms
            for word in (original, *synonyms.get(original, ()))))[:16]

        def match_fields(fields):
            if not terms:
                return "", []
            clauses, params = [], []
            for word in terms:
                pattern = _term_pattern(word)
                clauses.append("(" + " OR ".join(f"lower({field}) GLOB ?" for field in fields) + ")")
                params.extend(pattern for _ in fields)
            return " AND (" + " OR ".join(clauses) + ")", params

        def requested(number, name):
            return (level in ("all", number) and kind in ("all", name))

        queries, params = [], []
        if requested("1", "conversation"):
            clause, values = match_fields(("user_content", "assistant_content"))
            queries.append("""
                SELECT 'turn:' || CAST(id AS TEXT) AS id, '1' AS level,
                       'conversation' AS kind, scope,
                       user_content || char(10) || 'Jade: ' ||
                           assistant_content AS summary,
                       '' AS significance, created_at, source_platform,
                       source_account_id, source_author_name,
                       person_id AS source_person_id,
                       user_observed_at, assistant_observed_at, source_message_id
                FROM conversation_turns WHERE created_at>?
            """ + clause)
            params.extend(((_now() - timedelta(days=CONVERSATION_RETENTION_DAYS)).isoformat(), *values))

        allowed_kinds = (
            ("ordinary",) if level == "2" else
            ("core_self", "core_relationship") if level == "3" else
            ("ordinary", "core_self", "core_relationship"))
        if kind != "all":
            allowed_kinds = (kind,) if kind in allowed_kinds else ()
        if level in ("all", "2", "3") and allowed_kinds:
            placeholders = ",".join("?" for _ in allowed_kinds)
            clause, values = match_fields(("summary", "significance"))
            queries.append("""
                SELECT id, CASE WHEN kind='ordinary' THEN '2'
                                ELSE '3' END AS level,
                       kind, scope, summary, significance, created_at,
                       source_platform, source_account_id,
                       '' AS source_author_name, person_id AS source_person_id,
                       NULL AS user_observed_at, NULL AS assistant_observed_at, source_message_id
                FROM memories WHERE kind IN (""" + placeholders + """)
                  AND (expires_at IS NULL OR expires_at>?)
            """ + clause)
            params.extend((*allowed_kinds, _now().isoformat(), *values))

        if requested("3", "core_self"):
            clause, values = match_fields(("summary", "significance"))
            queries.append("""
                SELECT id, '3' AS level, 'core_self' AS kind,
                       source_scope AS scope, summary, significance,
                       created_at, source_platform, source_account_id,
                       '' AS source_author_name, '' AS source_person_id,
                       NULL AS user_observed_at, NULL AS assistant_observed_at, source_message_id
                FROM jade_self_core WHERE 1=1
            """ + clause)
            params.extend(values)

        if not queries:
            return {"status": "ok", "items": [], "next_cursor": None}

        sql = " UNION ALL ".join(queries)
        if _origin is not None:
            sql = ("SELECT * FROM (" + sql + ") WHERE source_message_id=? AND source_account_id=? "
                   "AND source_platform IN (?,?) AND scope=?")
            params.extend(_origin)
        if _context_ids is not None:
            if not 1 <= len(_context_ids) <= 15:
                raise ValueError("invalid context lookup")
            sql = "SELECT * FROM (" + sql + ") WHERE id IN (" + ",".join("?" for _ in _context_ids) + ")"
            params.extend(_context_ids)
        # A precise multi-word cue must beat a newer match on one common
        # word. Rank before pagination and keep the time/id order for ties.
        if len(raw_terms) > 1:
            hits = " + ".join("(lower(summary) GLOB ?)" for _ in dict.fromkeys(raw_terms))
            sql = ("SELECT * FROM (" + sql + ") ORDER BY (instr(lower(summary), ?) > 0) DESC, "
                   + "(" + hits + ") DESC, ")
            params.append(query.strip().casefold())
            params.extend(_term_pattern(term) for term in dict.fromkeys(raw_terms))
        else:
            sql += " ORDER BY "
        sql += "created_at DESC, id DESC LIMIT ? OFFSET ?"
        with self._db() as db:
            if include_preference_history:
                db.execute("BEGIN")
            rows = db.execute(sql, (*params, limit + 1, cursor)).fetchall()
            items = [dict(row) for row in rows[:limit]]
            autobiographical_ids = [item["id"] for item in items
                                    if item["kind"] == "core_self"
                                    and not item["source_person_id"]]
            provenance = {}
            if autobiographical_ids:
                references = db.execute("""
                    SELECT memory_id,source_platform,source_account_id,source_scope
                    FROM jade_self_core_access
                    WHERE memory_id IN (""" + ",".join(
                        "?" for _ in autobiographical_ids) + ")",
                    autobiographical_ids).fetchall()
                for ref in references:
                    provenance.setdefault(ref["memory_id"], []).append({
                        "platform": ref["source_platform"],
                        "account_id": ref["source_account_id"],
                        "scope": ref["source_scope"],
                    })
            for item in items:
                if not include_source_message_id:
                    item.pop("source_message_id", None)
                if item["kind"] == "core_self" and not item["source_person_id"]:
                    item["recorded_origins"] = provenance.get(item["id"]) or [{
                        "platform": item["source_platform"],
                        "account_id": item["source_account_id"],
                        "scope": item["scope"],
                    }]
            result = {
                "status": "ok", "items": items,
                "next_cursor": cursor + limit if len(rows) > limit else None,
            }
            if include_preference_history:
                return annotate_indexed_search(db, result, level=level, kind=kind,
                                               now=_now().isoformat())
            return result

    def thread_turns(self, key, *, platforms=(), scope=None, limit=48):
        """Recent observations by the same linked person. Never mix scopes in a reply."""
        _validate_key(key)
        if not (1 <= limit <= 48 and len(platforms) <= 5):
            raise ValueError("invalid thread page")
        cutoff = (_now() - timedelta(hours=CONVERSATION_RELOAD_HOURS)).isoformat()
        clauses = ["i.platform=?", "i.account_id=?", "t.created_at>=?",
                   "COALESCE(t.assistant_observed_at,t.user_observed_at,t.created_at)>=?"]
        params = [*key, cutoff, cutoff]
        if scope is not None:
            clauses.append("t.scope=?")
            params.append(scope)
        if platforms:
            clauses.append("t.source_platform IN (" + ",".join("?" for _ in platforms) + ")")
            params.extend(platforms)
        with self._db() as db:
            rows = db.execute("""
                SELECT t.id, t.scope, t.source_platform, t.source_message_id, t.source_account_id,
                       t.user_content, t.assistant_content,
                       COALESCE(t.assistant_observed_at,t.user_observed_at,t.created_at) AS observed
                FROM identities i JOIN conversation_turns t ON i.person_id=t.person_id WHERE """
                + " AND ".join(clauses) + " ORDER BY observed DESC,t.id DESC LIMIT ?",
                (*params, limit)).fetchall()
        return [dict(row) for row in rows]

    def topic_turns(self, key, words, *, platforms=(), scope=None, refs=()):
        """Shortlist original turns *before* pagination, including adjacent replies.

        Position counts everybody on the same transport in the same room.
        A short assent cannot jump over another speaker, even a namesake.
        The final join only returns the current verified person's own turns.
        """
        _validate_key(key)
        if (len(words) > 8 or len(platforms) > 5 or len(refs) > 6
                or any(not re.fullmatch(r"\w{2,64}", w) for w in words)):
            raise ValueError("invalid topic query")
        window = (timedelta(days=CONVERSATION_RETENTION_DAYS) if words
                  else timedelta(hours=CONVERSATION_RELOAD_HOURS))
        cutoff = (_now() - window).isoformat()
        where = ["t.created_at>?", "COALESCE(t.assistant_observed_at,t.user_observed_at,t.created_at)>?"]
        args = [cutoff, cutoff]
        if scope is not None:
            where.append("t.scope=?")
            args.append(scope)
        if platforms:
            where.append("t.source_platform IN (" + ",".join("?" for _ in platforms) + ")")
            args.extend(platforms)
        args.extend(key)
        score = []
        for word in words:
            score.append("(lower(t.user_content) GLOB ? OR lower(t.assistant_content) GLOB ?)")
            args.extend([_term_pattern(word)] * 2)
        if refs:
            score.append("(t.id IN (" + ",".join("?" for _ in refs) + "))")
            args.extend(refs)
        with self._db() as db:
            rows = db.execute(f"""
                WITH ordered AS (
                    SELECT t.id,t.scope,t.source_platform,
                           COALESCE(t.assistant_observed_at,t.user_observed_at,t.created_at) AS observed,
                           row_number() OVER (PARTITION BY t.scope,t.source_platform ORDER BY
                               COALESCE(t.assistant_observed_at,t.user_observed_at,t.created_at),t.id) AS pos
                    FROM conversation_turns t WHERE {" AND ".join(where)}
                ), mine AS (
                    SELECT o.* FROM ordered o JOIN conversation_turns t ON t.id=o.id
                    JOIN identities i ON i.person_id=t.person_id WHERE i.platform=? AND i.account_id=?
                ), hits AS (
                    SELECT m.*, {" + ".join(score) or "1"} AS score
                    FROM mine m JOIN conversation_turns t ON t.id=m.id
                    ORDER BY score DESC, m.observed DESC, m.id DESC LIMIT 20
                )
                SELECT m.*, t.source_message_id, t.source_account_id, t.source_author_name,
                       t.user_content,t.assistant_content,t.user_observed_at,t.assistant_observed_at,t.created_at
                FROM mine m JOIN conversation_turns t ON t.id=m.id
                WHERE EXISTS (SELECT 1 FROM hits h WHERE h.score>0 AND h.scope=m.scope
                    AND h.source_platform=m.source_platform AND m.pos BETWEEN h.pos-1 AND h.pos+3)
                ORDER BY m.observed,m.id""", args).fetchall()
        return [dict(row) for row in rows]

    def recent_topic_fragments(self, key, scope, *, cross_scope=False) -> list[str]:
        """Only verified person's bounded recent subjects, for query formulation."""
        records = self.thread_turns(key, scope=None if cross_scope else scope, limit=2)
        from .memory_relevance import utterance
        from .conversation_resume import topic_content
        fragments = []
        for record in records:
            text = utterance(record["user_content"], record["source_platform"])
            fragments.extend((text[:500], topic_content(record["assistant_content"])[:500]))
        return fragments

    def relationship_anchors(self, key, *, limit=2) -> list[dict]:
        """Personal relationship cues on greeting, not an access gate for recall."""
        _validate_key(key)
        if not 1 <= limit <= 4:
            raise ValueError("invalid relationship anchor limit")
        with self._db() as db:
            return [dict(row) for row in db.execute("""
                SELECT m.id,'3' AS level,m.kind,m.scope,m.summary,m.significance,
                       m.created_at,m.source_platform,m.source_account_id,
                       '' AS source_author_name,m.person_id AS source_person_id
                FROM memories m JOIN identities i ON i.person_id=m.person_id
                WHERE i.platform=? AND i.account_id=? AND m.kind='core_relationship'
                ORDER BY m.created_at DESC,m.id DESC LIMIT ?
            """, (*key, limit)).fetchall()]

    def retained_memory_ids(self, ids) -> set[str]:
        """Recheck existence/expiry after multi-query associative selection."""
        if not ids:
            return set()
        if len(ids) > 24 or any(not isinstance(ident, str) or len(ident) > 128 for ident in ids):
            raise ValueError("invalid memory ID selection")
        markers = ",".join("?" for _ in ids)
        # Match the exact canonical string emitted by search_global. Parse only
        # bounded SQLite integer keys; do not make a leading-zero alias valid.
        turn_ids = []
        for ident in ids:
            if re.fullmatch(r"turn:[1-9][0-9]{0,18}", ident):
                number = int(ident[5:])
                if number <= 2**63 - 1:
                    turn_ids.append(number)
        now = _now()
        sql = ("SELECT id FROM memories WHERE id IN (" + markers + ") "
               "AND (expires_at IS NULL OR expires_at>?) UNION ALL "
               "SELECT id FROM jade_self_core WHERE id IN (" + markers + ")")
        params = (*ids, now.isoformat(), *ids)
        if turn_ids:
            # Search the integer primary key instead of casting every retained
            # conversation row to a string. Same global scope and TTL.
            sql += (" UNION ALL SELECT 'turn:' || CAST(id AS TEXT) FROM conversation_turns "
                    "WHERE id IN (" + ",".join("?" for _ in turn_ids) + ") AND created_at>?")
            params += (*turn_ids, (now - timedelta(days=CONVERSATION_RETENTION_DAYS)).isoformat())
        with self._db() as db:
            rows = db.execute(sql, params).fetchall()
            return {row[0] for row in rows}

    def recall(self, key: tuple[str, str], scope: str, *, limit: int = 8) -> list[dict]:
        """Personal and current-channel memories; never another person's memories."""
        _validate_key(key)
        if not 1 <= limit <= 32:
            raise ValueError("invalid recall limit")
        with self._db() as db:
            rows = db.execute("""
                SELECT m.kind,m.scope,m.summary,m.significance,m.created_at
                FROM memories m JOIN identities i ON i.person_id=m.person_id
                WHERE i.platform=? AND i.account_id=?
                  AND m.scope=?
                  AND (m.expires_at IS NULL OR m.expires_at>?)
                ORDER BY CASE WHEN m.kind='ordinary' THEN 1 ELSE 0 END,
                         m.created_at DESC LIMIT ?
                """, (*key, scope, _now().isoformat(), limit)).fetchall()
        return [dict(row) for row in rows]

    def recall_linked(self, key: tuple[str, str], scope: str, *,
                      limit: int = 4) -> list[dict]:
        """Curated memories from other scopes of explicitly linked accounts.

        Call only from a verified PRIVATE conversation. Public channels must
        continue to use recall() alone. Raw conversation history stays scoped.
        """
        _validate_key(key)
        if (not isinstance(scope, str) or not 1 <= len(scope) <= 256
                or type(limit) is not int or not 1 <= limit <= 16):
            raise ValueError("invalid linked memory recall")
        with self._db() as db:
            identity = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?",
                key).fetchone()
            if identity is None:
                return []
            person_id = identity["person_id"]
            linked = db.execute(
                "SELECT COUNT(*) FROM identities WHERE person_id=?",
                (person_id,)).fetchone()[0]
            if linked < 2:
                return []  # Standalone accounts keep channel isolation.
            rows = db.execute("""
                SELECT kind,scope,summary,significance,created_at,source_platform
                FROM memories
                WHERE person_id=? AND scope<>?
                  AND (expires_at IS NULL OR expires_at>?)
                ORDER BY CASE WHEN kind='ordinary' THEN 1 ELSE 0 END,
                         created_at DESC LIMIT ?
            """, (person_id, scope, _now().isoformat(), limit)).fetchall()
        return [dict(row) for row in rows]

    def list_for_account(self, key: tuple[str, str]) -> list[dict]:
        _validate_key(key)
        with self._db() as db:
            rows = db.execute("""
                SELECT m.id,m.kind,m.scope,m.summary,m.significance,
                       m.created_at,m.expires_at
                FROM memories m JOIN identities i ON i.person_id=m.person_id
                WHERE i.platform=? AND i.account_id=? ORDER BY m.created_at DESC
                """, key).fetchall()
        return [dict(row) for row in rows]

    def delete_memory(self, key: tuple[str, str], memory_id: str) -> bool:
        """Explicit correction/erasure by owner, including Core."""
        _validate_key(key)
        with self._db() as db:
            row = db.execute("""
                DELETE FROM memories WHERE id=? AND person_id=(
                    SELECT person_id FROM identities WHERE platform=? AND account_id=?)
                """, (memory_id, *key))
            return row.rowcount > 0

    def prune_ordinary(self) -> int:
        with self._db() as db:
            deleted = db.execute(
                "DELETE FROM memories WHERE kind='ordinary' AND expires_at<=?",
                (_now().isoformat(),))
            return deleted.rowcount

    def prune_conversation_turns(self) -> int:
        """Delete raw conversations older than seven days; never Core rows."""
        cutoff = (_now() - timedelta(days=CONVERSATION_RETENTION_DAYS)).isoformat()
        with self._db() as db:
            deleted = db.execute(
                "DELETE FROM conversation_turns WHERE created_at<=?", (cutoff,))
            return deleted.rowcount

    def prune_expired(self) -> tuple[int, int]:
        """Periodic housekeeping: expired level-1 turns and ordinary level-2.

        Retention never deletes a Core Memory. Explicit user erasure remains
        possible independently of these automatic timers.
        """
        now = _now()
        with self._db() as db:
            turns = db.execute(
                "DELETE FROM conversation_turns WHERE created_at<=?",
                ((now - timedelta(days=CONVERSATION_RETENTION_DAYS)).isoformat(),)
            ).rowcount
            ordinary = db.execute(
                "DELETE FROM memories WHERE kind='ordinary' AND expires_at<=?",
                (now.isoformat(),)
            ).rowcount
        return (turns, ordinary)

    def append_conversation_turn(self, key: tuple[str, str], scope: str, *,
                                 source_platform: str, message_id: str,
                                 user_content: str, assistant_content: str,
                                 source_author_name: str = "",
                                 expected_person_id: str | None = None,
                                 user_observed_at: str | None = None,
                                 assistant_observed_at: str | None = None) -> bool:
        """Persist a complete delivered turn only for an opted-in verified person.

        A blank transport message ID is stored as NULL so consecutive local turns
        cannot accidentally overwrite or deduplicate each other.
        """
        turn = RecordedTurn(source_platform, message_id, user_content, assistant_content,
                            source_author_name, user_observed_at, assistant_observed_at)
        return bool(self.append_conversation_turns(key, scope, [turn],
                                                  expected_person_id=expected_person_id))

    def append_conversation_turns(self, key: tuple[str, str], scope: str, turns: list[RecordedTurn],
                                  *, expected_person_id: str | None = None) -> int:
        """Commit a small ordered batch for one verified speaker, or none."""
        _validate_key(key)
        if not isinstance(scope, str) or not 1 <= len(scope) <= 256 or not 1 <= len(turns) <= 16:
            raise ValueError("invalid conversation batch")
        for turn in turns:
            if (not isinstance(turn.source_platform, str) or not 1 <= len(turn.source_platform) <= 32
                    or not isinstance(turn.message_id, str) or len(turn.message_id) > 128
                    or not isinstance(turn.user_content, str) or not 1 <= len(turn.user_content) <= 5000
                    or not isinstance(turn.assistant_content, str) or not 1 <= len(turn.assistant_content) <= 5000):
                raise ValueError("invalid conversation turn")
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone()
            if row is None or (expected_person_id is not None
                               and row["person_id"] != expected_person_id):
                return 0
            return db.executemany("""
                INSERT OR IGNORE INTO conversation_turns
                  (person_id,scope,source_platform,source_message_id,
                   source_account_id,source_author_name,
                   user_content,assistant_content,created_at,user_observed_at,assistant_observed_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, ((row["person_id"], scope, t.source_platform, t.message_id or None,
                   key[1], t.source_author_name[:120], t.user_content, t.assistant_content,
                   _now().isoformat(), known_timestamp(t.user_observed_at), known_timestamp(t.assistant_observed_at))
                  for t in turns)).rowcount

    def latest_mobile_turn(self, owner: tuple[str, str]) -> dict | None:
        """Latest confirmed mobile write within the ordinary history window."""
        _validate_key(owner)
        cutoff = (_now() - timedelta(hours=CONVERSATION_RELOAD_HOURS)).isoformat()
        with self._db() as db:
            # Late Live flushes must not displace a more recent classic reply.
            row = db.execute("""
                SELECT t.source_message_id, t.user_content, t.assistant_content,
                       COALESCE(t.assistant_observed_at,t.user_observed_at,t.created_at) AS observed
                FROM identities i JOIN conversation_turns t ON i.person_id=t.person_id
                WHERE i.platform=? AND i.account_id=? AND t.source_account_id=i.account_id
                  AND t.scope='person' AND t.source_platform='mobile' AND t.created_at>=?
                  AND COALESCE(t.assistant_observed_at,t.user_observed_at,t.created_at)>=?
                ORDER BY observed DESC,t.id DESC LIMIT 1
            """, (*owner, cutoff, cutoff)).fetchone()
        return dict(row) if row else None

    def recent_conversation_turns(self, key: tuple[str, str], scope: str,
                                  *, within_hours: int = CONVERSATION_RELOAD_HOURS,
                                  include_timestamps: bool = False) -> list[dict]:
        """Return ALL verified-account turns within a rolling 24h window.

        No count-based SQL LIMIT; ordering and channel/identity isolation are
        preserved. The database only retains seven days of full transcripts.
        """
        _validate_key(key)
        if not isinstance(scope, str) or not 1 <= len(scope) <= 256:
            raise ValueError("invalid conversation history scope")
        if type(within_hours) is not int or not 1 <= within_hours <= 168:
            raise ValueError("invalid history recovery window")
        cutoff = (_now() - timedelta(hours=within_hours)).isoformat()
        with self._db() as db:
            row = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone()
            if row is None:
                return []
            turns = db.execute("""
                SELECT user_content, assistant_content, created_at,
                       user_observed_at, assistant_observed_at FROM conversation_turns
                WHERE person_id=? AND scope=? AND created_at>=?
                ORDER BY created_at ASC,id ASC
            """, (row["person_id"], scope, cutoff)).fetchall()
        result = []
        for turn in turns:
            for role in ("user", "assistant"):
                content = turn[role + "_content"]
                result.append(history_entry(role, content, turn[role + "_observed_at"],
                                            saved_at=turn["created_at"])
                              if include_timestamps else {"role": role, "content": content})
        return result

    def begin_link(self, key: tuple[str, str], *, ttl_seconds: int = 300,
                   target: tuple[str, str] | None = None) -> str:
        """Generate a one-time, short-lived secret for *another* authenticated account.

        Unbound legacy tokens must stay private. Target-bound v1 codes may be
        confirmed in a public chat, since only the verified target can redeem.
        """
        _validate_key(key)
        if not 30 <= ttl_seconds <= 600:
            raise ValueError("invalid link TTL")
        if target is not None:
            _validate_key(target)
            if target[0] == key[0]:
                raise ValueError("identity links must cross platforms")
        token = secrets.token_urlsafe(24)
        if target is not None:
            # Trust the target identity supplied by its authenticated connector.
            # The target-bound token cannot be redeemed by another chatter.
            token = f"v1.{target[0]}.{target[1]}.{token}"
        digest = hashlib.sha256(token.encode()).hexdigest()
        with self._db() as db:
            # Pin identity/consent and the mutation in one write transaction.
            db.execute("BEGIN IMMEDIATE")
            if not db.execute(
                "SELECT 1 FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone():
                raise PermissionError("opt-in required for source account")
            db.execute("DELETE FROM link_challenges WHERE expires_at<=?",
                       (_now().isoformat(),))
            # Keep at most one outstanding code per verified source account.
            # A new request invalidates the previous code rather than allowing
            # an unbounded pile of outstanding identity challenges.
            db.execute("DELETE FROM link_challenges WHERE platform=? AND account_id=?",
                       key)
            db.execute("INSERT INTO link_challenges VALUES (?,?,?,?)",
                       (digest, *key, (_now() + timedelta(seconds=ttl_seconds)).isoformat()))
        return token

    def complete_link(self, target: tuple[str, str], token: str) -> bool:
        """Prove control of both accounts by making each call under its trusted ID.

        Legacy unbound codes are for internal API only; public confirmation
        first verifies the target-bound v1 prefix against the trusted account.
        """
        _validate_key(target)
        if not isinstance(token, str) or len(token) > 128:
            return False
        if token.startswith("v1."):
            fields = token.split(".", 3)
            if (len(fields) != 4 or tuple(fields[1:3]) != target
                    or len(fields[3]) < 24):
                return False
        digest = hashlib.sha256(token.encode()).hexdigest()
        with self._db() as db:
            # Pin identity/consent and the mutation in one write transaction.
            db.execute("BEGIN IMMEDIATE")
            challenge = db.execute(
                "SELECT platform,account_id FROM link_challenges "
                "WHERE token_hash=? AND expires_at>?",
                (digest, _now().isoformat()),
            ).fetchone()
            if challenge is None:
                return False
            source = (challenge["platform"], challenge["account_id"])
            if source == target or source[0] == target[0]:
                return False  # Cross-platform only; same-provider accounts not merged.
            first = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", source
            ).fetchone()
            second = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", target
            ).fetchone()
            if first is None or second is None:
                return False
            a, b = first["person_id"], second["person_id"]
            if a != b:
                # A core must never be silently discarded during identity linking;
                # source account is part of the uniqueness key.
                # Preserve complete opt-in conversation history before deleting the old
                # person; ON DELETE CASCADE would otherwise silently erase it.
                db.execute("UPDATE memories SET person_id=? WHERE person_id=?", (a, b))
                db.execute("UPDATE conversation_turns SET person_id=? WHERE person_id=?", (a, b))
                db.execute("UPDATE identities SET person_id=? WHERE person_id=?", (a, b))
                db.execute("DELETE FROM persons WHERE id=?", (b,))
            db.execute("DELETE FROM link_challenges WHERE token_hash=?", (digest,))
            return True

    def unlink(self, key: tuple[str, str]) -> bool:
        """Detach a platform, preserving only memories sourced by that account."""
        _validate_key(key)
        with self._db() as db:
            # Pin identity/consent and the mutation in one write transaction.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT person_id FROM identities WHERE platform=? AND account_id=?", key
            ).fetchone()
            if not row:
                return False
            person = row["person_id"]
            size = db.execute("SELECT COUNT(*) FROM identities WHERE person_id=?",
                              (person,)).fetchone()[0]
            if size <= 1:
                return False
            # Old turn rows identify a platform but not a specific account.
            # Refuse ambiguous detachments rather than misassign private history.
            same_platform = db.execute(
                "SELECT COUNT(*) FROM identities WHERE person_id=? AND platform=?",
                (person, key[0])).fetchone()[0]
            if same_platform != 1:
                return False
            separate = uuid.uuid4().hex
            db.execute("INSERT INTO persons(id,created_at) VALUES (?,?)",
                       (separate, _now().isoformat()))
            db.execute("UPDATE identities SET person_id=? WHERE platform=? AND account_id=?",
                       (separate, *key))
            db.execute("""
                UPDATE memories SET person_id=?
                WHERE person_id=? AND source_platform=? AND source_account_id=?
            """, (separate, person, *key))
            # Both authenticated PWA and the private PC microphone represent
            # Goldaj; their stored source_platform fields are distinct even
            # though identity_of maps them to a single account key.
            if key == ("microphone", "goldaj"):
                platforms = ("microphone", "mobile")
            elif key[0] == "discord":
                # Discord text and voice carry separate transport labels but
                # share the same verified Discord identity.
                platforms = ("discord", "discord_voice")
            else:
                platforms = (key[0],)
            db.execute(
                "UPDATE conversation_turns SET person_id=? "
                "WHERE person_id=? AND source_platform IN (" +
                ",".join("?" for _ in platforms) + ")",
                (separate, person, *platforms))
            db.execute("DELETE FROM link_challenges WHERE platform=? AND account_id=?", key)
            return True
