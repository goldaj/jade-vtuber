"""Derived memory signals. No duplicate transcript, no change to source retention."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
import math
import time
import uuid

from .memory_associations import keywords
from .memory_relevance import subject_text

DAY = 86400
WINDOWS = (1, 7, 30)
FIELDS = ("loaded", "consulted", "used", "confirmed", "rejected")


def create_signal_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS recall_observations (
        memory_id TEXT NOT NULL, turn TEXT NOT NULL, observed REAL NOT NULL,
        loaded INTEGER NOT NULL, consulted INTEGER NOT NULL, used INTEGER NOT NULL,
        feedback INTEGER NOT NULL DEFAULT 0 CHECK(feedback BETWEEN -1 AND 1),
        PRIMARY KEY(memory_id,turn))""")
    db.execute("""CREATE INDEX IF NOT EXISTS idx_recall_window
                  ON recall_observations(observed DESC)""")
    db.execute("""CREATE INDEX IF NOT EXISTS idx_recall_turn
                  ON recall_observations(turn)""")
    db.execute("""CREATE TABLE IF NOT EXISTS recall_vectors (
        memory_id TEXT PRIMARY KEY, version TEXT NOT NULL, embedding BLOB NOT NULL)""")
    for table, fields in (("conversation_turns", "user_content, assistant_content"),
                          ("memories", "summary, significance"),
                          ("jade_self_core", "summary, significance")):
        ref = "'turn:' || OLD.id" if table == "conversation_turns" else "OLD.id"
        for name, operation in (("delete", "DELETE"), ("edit", "UPDATE OF " + fields)):
            db.execute(f"""CREATE TRIGGER IF NOT EXISTS recall_{name}_{table}
                AFTER {operation} ON {table} BEGIN
                    DELETE FROM recall_vectors WHERE memory_id = {ref};
                    DELETE FROM recall_observations WHERE memory_id = {ref};
                END""")
    db.execute("DELETE FROM recall_observations WHERE observed < ?", (time.time() - 30 * DAY,))


def source_rows(now, retention_days):
    """The vector worker and write receipts both recheck the original rows."""
    return ("""SELECT id AS ref,summary AS text_value,created_at AS created,2 AS priority
              FROM memories WHERE expires_at IS NULL OR expires_at>?
              UNION ALL SELECT id,summary,created_at,3 FROM jade_self_core
              UNION ALL SELECT 'turn:' || id, user_content || char(10) || assistant_content,
                               created_at,1 FROM conversation_turns WHERE created_at>?""",
            (now.isoformat(), (now - timedelta(days=retention_days)).isoformat()))


def utility(windows):
    """Reliability and capped exposure. Merely loading a row cannot reinforce it."""
    quality, frequency = 0.0, 0.0
    for days, weight in ((1, .5), (7, .3), (30, .2)):
        if not windows:
            break
        w = windows[days]
        positive = w["used"] + 2 * w["confirmed"]
        negative = 3 * w["rejected"] + .12 * max(0, w["consulted"] - w["used"] - w["confirmed"])
        quality += weight * (positive - negative) / (1 + positive + negative)
        frequency += weight * min(1., math.log1p(w["used"] + w["confirmed"]) / math.log(6))
    return quality, frequency


def rank_score(item, subject, windows, *, person=None, now=None):
    """Seven independent signals. Size breaks near ties without erasing a Core."""
    now = now or datetime.now(timezone.utc)
    terms = set(keywords(subject))
    words = set(keywords(subject_text(item) + " " + item.get("significance", "")))
    overlap = len(terms & words)
    lexical = min(1., overlap / max(1, min(3, len(terms))) + .15 * bool(overlap))
    similarity = item.get("_similarity", 0)
    relevance = max(lexical, similarity)
    importance = {"3": 1., "2": .6, "1": .22}.get(item["level"], 0)
    quality, frequency = utility(windows)
    actor = bool(person and item.get("source_person_id") == person)
    try:
        age = max(0., (now - datetime.fromisoformat(item["created_at"])).total_seconds() / DAY)
    except (ValueError, KeyError, TypeError):
        age = 365.
    related = 1. if item.get("association", {}).get("status") == "origine vérifiée" else (
        .5 if item.get("association") else 0.)
    score = (.35 * relevance + .15 * importance + .15 * quality + .10 * actor
             + .10 / (1 + age / 30) + .10 * related + .05 * frequency)
    if item.get("_contested"):
        score -= .18
    return score / (1 + min(.12, len(item["summary"]) / 6000))


def evidence(ref, summary, question, answer):
    """Estimated reuse requires specific evidence beyond the user's own words."""
    if len(ref) >= 8 and ref in answer:
        return True
    distinct = set(keywords(summary)) - set(keywords(question))
    matches = distinct & set(keywords(answer))
    return len(matches) >= 2 or any(len(word) >= 9 for word in matches)


def receipt(plan, question, answer):
    loaded = {item["id"]: item for fragment in plan.memory_refs.values()
              for item in getattr(fragment, "rows", ())}
    entries = {**loaded, **plan.consulted}
    if not entries:
        return ()
    return tuple((ref, plan.receipt_id, int(ref in loaded), int(ref in plan.consulted),
                  int(evidence(ref, item.get("summary", ""), question, answer)))
                 for ref, item in entries.items())


class RecallLedger:
    def __init__(self, store, retention_days):
        self.store = store
        self.retention_days = retention_days
        self.listener = None

    def changed(self):
        listener = self.listener
        if listener is not None:
            loop, refresh = listener
            try:
                loop.call_soon_threadsafe(refresh)
            except RuntimeError:
                pass  # The app closed between the commit and the notification.

    def append(self, entries, *, now=None):
        if not entries:
            return
        now = time.time() if now is None else now
        query, args = source_rows(datetime.fromtimestamp(now, timezone.utc), self.retention_days)
        with self.store.transaction() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM recall_observations WHERE observed<?", (now - 30 * DAY,))
            db.executemany(f"""
                INSERT INTO recall_observations(memory_id,turn,observed,loaded,consulted,used)
                SELECT ref,?,?,?,?,? FROM ({query}) WHERE ref=?
                ON CONFLICT(memory_id,turn) DO UPDATE SET
                    loaded=MAX(loaded,excluded.loaded), consulted=MAX(consulted,excluded.consulted),
                    used=MAX(used,excluded.used)
            """, [(turn, now, loaded, consulted, used, *args, ref)
                  for ref, turn, loaded, consulted, used in entries])

    def feedback(self, ref, turn, value):
        if type(value) is not int or value not in (-1, 0, 1):
            raise ValueError("invalid recall feedback")
        with self.store.transaction() as db:
            return bool(db.execute("""UPDATE recall_observations SET feedback=?
                WHERE memory_id=? AND turn=? AND observed>=?""",
                (value, ref, turn, time.time() - 30 * DAY)).rowcount)

    def feedback_for(self, turn):
        with self.store.transaction() as db:
            return {r["memory_id"]: r["feedback"] for r in db.execute(
                "SELECT memory_id,feedback FROM recall_observations WHERE turn=? AND observed>=?",
                (turn, time.time() - 30 * DAY))}

    def consult(self, items, *, plan=None):
        if plan is not None:
            plan.consulted.update((item["id"], item) for item in items if "id" in item)
        turn = plan.receipt_id if plan is not None else uuid.uuid4().hex
        return [(item["id"], turn, 0, 1, 0) for item in items if "id" in item]

    def windows(self, *, now=None):
        now = time.time() if now is None else now
        with self.store.transaction() as db:
            # Aggregate identical windows in SQLite instead of materialising a
            # month of turn receipts in Python. Bucket ages are inclusive.
            rows = db.execute("""SELECT memory_id,
                CASE WHEN observed>=? THEN 1 WHEN observed>=? THEN 7 ELSE 30 END AS window_days,
                SUM(loaded) AS loaded, SUM(consulted) AS consulted, SUM(used) AS used,
                SUM(feedback=1) AS confirmed, SUM(feedback=-1) AS rejected
                FROM recall_observations WHERE observed BETWEEN ? AND ?
                GROUP BY memory_id,window_days""",
                (now - DAY, now - 7 * DAY, now - 30 * DAY, now)).fetchall()
        result = defaultdict(lambda: {d: dict.fromkeys(FIELDS, 0) for d in WINDOWS})
        for row in rows:
            for days, signals in result[row["memory_id"]].items():
                if days >= row["window_days"]:
                    for name in FIELDS:
                        signals[name] += row[name]
        return dict(result)
