"""Synthetic SQLite regression for canonical retained IDs (NRM-07)."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.memory_store import MemoryStore


class RetainedIndexTests(unittest.TestCase):
    def test_exact_turn_ids_keep_global_recall_and_expiry(self):
        with tempfile.TemporaryDirectory() as temp:
            store = MemoryStore(Path(temp).resolve() / "memory.sqlite3")
            key = ("microphone", "goldaj")
            store.enable(key)
            for i in range(2):
                self.assertTrue(store.append_conversation_turn(
                    key, "person", source_platform="microphone", message_id=str(i+1),
                    user_content="synthetic", assistant_content="synthetic"))
            with store.transaction() as db:
                rows = db.execute("SELECT id FROM conversation_turns ORDER BY id").fetchall()
                first, second = [r[0] for r in rows]
                db.execute("UPDATE conversation_turns SET created_at=? WHERE id=?",
                           ((datetime.now(timezone.utc) - timedelta(days=8)).isoformat(), second))
                plan = db.execute("EXPLAIN QUERY PLAN SELECT id FROM conversation_turns WHERE id IN (?) AND created_at>?",
                                  (first, "2000-01-01")).fetchall()
                self.assertTrue(any("INTEGER PRIMARY KEY" in r[3] for r in plan))
            canonical = f"turn:{first}"
            aliases = [f"turn:0{first}", f"turn:+{first}", "turn:9223372036854775808", f"turn:{second}"]
            self.assertEqual(store.retained_memory_ids([canonical, *aliases]), {canonical})
            self.assertEqual(store.retained_memory_ids(aliases), set())
            self.assertEqual(store.retained_memory_ids(["unknown"]), set())
            self.assertEqual(store.retained_memory_ids([]), set())
            with store.transaction() as db:
                db.execute("DELETE FROM conversation_turns WHERE id=?", (first,))
            self.assertEqual(store.retained_memory_ids([canonical]), set())


    def test_global_indexes_preserve_exact_results_and_page_order(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "memory.sqlite3"
            store = MemoryStore(path)
            key = ("microphone", "goldaj")
            store.enable(key)
            for i in range(25):
                store.append_conversation_turn(key, "person", source_platform="microphone",
                    message_id=str(i+1), user_content="marker synthetic", assistant_content="reply")
                store.put(key, kind="ordinary", scope="person", summary=f"marker ordinary {i}")
            for i in range(5):
                store.put_self_core(key, summary=f"marker core {i}")
            now = datetime.now(timezone.utc).isoformat()
            with store.transaction() as db:
                # Deliberately tie timestamps and preserve the lexicographic
                # turn:9 / turn:10 ordering, not a numerical reinterpretation.
                for table in ("conversation_turns", "memories", "jade_self_core"):
                    db.execute(f"UPDATE {table} SET created_at=?", (now,))
                db.execute("UPDATE conversation_turns SET created_at=? WHERE id=1",
                           ((datetime.now(timezone.utc)-timedelta(days=8)).isoformat(),))
                db.execute("UPDATE memories SET expires_at=? WHERE summary='marker ordinary 0'",
                           ((datetime.now(timezone.utc)-timedelta(days=1)).isoformat(),))
                plan = db.execute("""EXPLAIN QUERY PLAN SELECT 'turn:' || CAST(id AS TEXT) AS id,
                    created_at FROM conversation_turns WHERE created_at>?
                    ORDER BY created_at DESC,id DESC LIMIT 15""", ("2000-01-01",)).fetchall()
                self.assertTrue(any("idx_conversation_global_recent" in r[3] for r in plan))
            cases = [(level, query, cursor) for level in ("all", "1", "2", "3")
                     for query in ("", "marker", "absent") for cursor in (0, 7, 17)]
            def collect():
                return [store.search_global(level=level, query=query, cursor=cursor, limit=7)
                        for level, query, cursor in cases]
            indexed = collect()
            with store.transaction() as db:
                for index in ("idx_conversation_global_recent", "idx_memories_global_recent",
                              "idx_self_core_global_recent"):
                    db.execute(f"DROP INDEX {index}")
            self.assertEqual(collect(), indexed)
