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
