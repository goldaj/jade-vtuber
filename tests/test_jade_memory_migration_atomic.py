"""NRM-13: migrations are atomic and old backups remain restorable."""
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from src.jade_runtime import memory_store
from src.jade_runtime.memory_store import MemoryStore, SCHEMA_VERSION
from src.jade_runtime.memory_transfer import export_memory, import_memory

OWNER = ("microphone", "goldaj")


def inspect(path):
    with closing(sqlite3.connect(path)) as db:
        return (
            db.execute("PRAGMA user_version").fetchone()[0],
            tuple(row[1] for row in db.execute("PRAGMA table_info(conversation_turns)")),
            tuple(db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")),
            tuple(db.execute("SELECT * FROM conversation_turns ORDER BY id")),
        )


class MemoryMigrationTests(unittest.TestCase):
    def make_v8(self, path):
        store = MemoryStore(path)
        store.enable(OWNER)
        self.assertTrue(store.append_conversation_turn(
            OWNER, "person", source_platform="microphone", message_id="legacy",
            user_content="Synthetic question", assistant_content="Synthetic reply"))
        self.assertTrue(store.put(OWNER, kind="ordinary", scope="person",
                                  summary="Synthetic fact", message_id="legacy"))
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("ALTER TABLE conversation_turns DROP COLUMN user_observed_at")
            db.execute("ALTER TABLE conversation_turns DROP COLUMN assistant_observed_at")
            db.execute("DROP TABLE cognitive_trait_heads")
            db.execute("DROP TABLE cognitive_trait_events")
            db.execute("PRAGMA user_version=8")

    def test_failed_upgrade_rolls_back_ddl_and_retries(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root).resolve() / "memory.sqlite3"
            self.make_v8(path)
            before = inspect(path)
            original = memory_store.create_traits_schema

            def fail(db):
                original(db)
                raise RuntimeError("synthetic migration failure")

            with patch.object(memory_store, "create_traits_schema", side_effect=fail):
                with self.assertRaisesRegex(RuntimeError, "synthetic migration failure"):
                    MemoryStore(path)
            self.assertEqual(inspect(path), before)
            store = MemoryStore(path)
            version, columns, tables, turns = inspect(path)
            self.assertEqual(version, SCHEMA_VERSION)
            self.assertIn("user_observed_at", columns)
            self.assertIn("assistant_observed_at", columns)
            self.assertIn(("cognitive_trait_events",), tables)
            self.assertEqual(turns, tuple(row + (None, None) for row in before[3]))
            self.assertEqual(store.search_global(query="Synthetic fact", level="2")["items"][0]["summary"],
                             "Synthetic fact")

    def test_fresh_failure_leaves_no_partial_schema(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root).resolve() / "memory.sqlite3"
            with patch.object(memory_store, "create_traits_schema", side_effect=RuntimeError("fail")):
                with self.assertRaises(RuntimeError):
                    MemoryStore(path)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)
                self.assertEqual(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(), [])
            MemoryStore(path)
            self.assertEqual(inspect(path)[0], SCHEMA_VERSION)

    def test_backup_restore_then_forward_upgrade_preserves_original(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root).resolve()
            original = root / "old.sqlite3"
            restored = root / "restored.sqlite3"
            archive = root / "backup.zip"
            self.make_v8(original)
            before = inspect(original)
            export_memory(original, archive)
            import_memory(archive, restored)
            self.assertEqual(inspect(restored), before)
            migrated = MemoryStore(restored)
            self.assertEqual(inspect(original), before)
            self.assertEqual(inspect(restored)[0], SCHEMA_VERSION)
            with closing(sqlite3.connect(original)) as db:
                person = db.execute("SELECT person_id FROM identities WHERE platform=? AND account_id=?", OWNER).fetchone()[0]
            self.assertEqual(migrated.account(OWNER), person)
            self.assertEqual(inspect(original), before)
            self.assertEqual(migrated.search_global(query="Synthetic fact", level="2")["items"][0]["summary"],
                             "Synthetic fact")
            with self.assertRaises(FileExistsError):
                import_memory(archive, restored)
