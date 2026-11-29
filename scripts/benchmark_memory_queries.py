"""Reproduce the NRM-07 synthetic global lookup experiment without private data.

Reduced projection, identical relevant predicates/ordering/indexes. No timing
assertions; report the missing-key regression and extra SQLite pages as well.
"""
import sqlite3
import time
import statistics
from datetime import datetime, timedelta, timezone

def main():
    db = sqlite3.connect(":memory:")
    try:
        db.executescript("""
        CREATE TABLE conversation_turns(id INTEGER PRIMARY KEY,person_id TEXT,scope TEXT,user_content TEXT,assistant_content TEXT,created_at TEXT);
        CREATE INDEX idx_conversation_turns_scope ON conversation_turns(person_id,scope,id DESC);
        CREATE INDEX idx_conversation_turns_recent ON conversation_turns(person_id,scope,created_at,id);
        CREATE TABLE memories(id TEXT PRIMARY KEY,person_id TEXT,scope TEXT,kind TEXT,summary TEXT,significance TEXT,created_at TEXT,expires_at TEXT);
        CREATE INDEX idx_memory_owner ON memories(person_id,scope,kind,created_at);
        CREATE TABLE jade_self_core(id TEXT PRIMARY KEY,summary TEXT,significance TEXT,created_at TEXT);
        CREATE INDEX idx_jade_self_core_recency ON jade_self_core(created_at DESC);
        """)
        start = datetime(2026, 11, 22, tzinfo=timezone.utc)
        rows, memories, core = [], [], []
        for i in range(1, 100001):
            stamp = (start + timedelta(seconds=i // 10)).isoformat()
            word = "rare_marker" if i % 100 == 0 else "standard"
            rows.append((i, str(i % 20), "person", word + " synthetic text", "synthetic reply", stamp))
            if i % 2 == 0:
                memories.append((f"{i:032x}", str(i % 20), "person",
                                 "ordinary" if i % 6 else "core_relationship", word + " memory", "", stamp,
                                 "2027-01-01T00:00:00+00:00" if i % 6 else None))
            if i % 100 == 0:
                core.append((f"{i:032x}", word + " core", "", stamp))
        db.executemany("INSERT INTO conversation_turns VALUES (?,?,?,?,?,?)", rows)
        db.executemany("INSERT INTO memories VALUES (?,?,?,?,?,?,?,?)", memories)
        db.executemany("INSERT INTO jade_self_core VALUES (?,?,?,?)", core)
        db.commit()
        cutoff = start.isoformat()
        now = "2026-11-29T00:00:00+00:00"
        n1 = "SELECT 'turn:' || CAST(id AS TEXT) AS id,created_at,user_content AS summary FROM conversation_turns WHERE created_at>?"
        n2 = "SELECT id,created_at,summary FROM memories WHERE kind IN ('ordinary') AND (expires_at IS NULL OR expires_at>?)"
        n1_kw = n1 + " AND (LOWER(user_content) LIKE ? OR LOWER(assistant_content) LIKE ?)"
        all_kw = n1_kw + """ UNION ALL SELECT id,created_at,summary FROM memories
            WHERE kind IN ('ordinary','core_relationship','core_self') AND (expires_at IS NULL OR expires_at>?)
            AND (LOWER(summary) LIKE ? OR LOWER(significance) LIKE ?)
            UNION ALL SELECT id,created_at,summary FROM jade_self_core
            WHERE (LOWER(summary) LIKE ? OR LOWER(significance) LIKE ?)"""
        suffix = " ORDER BY created_at DESC,id DESC LIMIT ? OFFSET ?"
        rare, absent = "%rare_marker%", "%absent%"
        cases = {
            "N1_recent": (n1, (cutoff, 15, 0)),
            "N2_recent": (n2, (now, 15, 0)),
            "N1_keyword": (n1_kw, (cutoff, rare, rare, 15, 0)),
            "all_keyword": (all_kw, (cutoff, rare, rare, now, rare, rare, rare, rare, 15, 0)),
            "all_missing": (all_kw, (cutoff, absent, absent, now, absent, absent, absent, absent, 15, 0)),
        }
        def sample():
            result = {}
            for name, (sql, args) in cases.items():
                sql += suffix
                expected = db.execute(sql, args).fetchall()
                durations = []
                for _ in range(25):
                    started = time.perf_counter_ns()
                    actual = db.execute(sql, args).fetchall()
                    durations.append((time.perf_counter_ns() - started) / 1e6)
                    assert actual == expected
                result[name] = (expected, statistics.median(durations), sorted(durations)[23],
                                [r[3] for r in db.execute("EXPLAIN QUERY PLAN " + sql, args)])
            return result
        def size():
            return db.execute("PRAGMA page_count").fetchone()[0] * db.execute("PRAGMA page_size").fetchone()[0]
        before, size_before = sample(), size()
        db.executescript("""
        CREATE INDEX idx_conversation_global_recent ON conversation_turns(created_at DESC, ('turn:' || CAST(id AS TEXT)) DESC);
        CREATE INDEX idx_memories_global_recent ON memories(created_at DESC,id DESC);
        CREATE INDEX idx_self_core_global_recent ON jade_self_core(created_at DESC,id DESC);
        """)
        after, size_after = sample(), size()
        print("SQLite bytes:", size_before, "->", size_after)
        for name in cases:
            assert before[name][0] == after[name][0], name
            print(name, "p50/p95 ms:", tuple(round(v, 4) for v in before[name][1:3]),
                  "->", tuple(round(v, 4) for v in after[name][1:3]))
            print("  before:", before[name][3], "\n  after:", after[name][3])
    finally:
        db.close()

if __name__ == "__main__":
    main()
