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
            for table in ("memories", "jade_self_core"):
                db.execute(f"DROP TRIGGER invalidate_preference_{table}")
                db.execute(f"DROP TRIGGER invalidate_literal_{table}")
            db.execute("DROP TABLE jade_preference_observations")
            db.execute("DROP TABLE jade_literal_claims")
            for index in ("idx_conversation_global_recent", "idx_memories_global_recent",
                          "idx_self_core_global_recent"):
                db.execute(f"DROP INDEX {index}")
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


    def test_late_schema_failure_reverts_all_new_indexes(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root).resolve() / "memory.sqlite3"
            self.make_v8(path)
            def schema():
                with closing(sqlite3.connect(path)) as db:
                    return db.execute("SELECT type,name,sql FROM sqlite_master ORDER BY type,name").fetchall()
            before = schema()
            original = memory_store.create_claim_schema
            def fail(db):
                original(db)
                raise RuntimeError("late synthetic failure")
            with patch.object(memory_store, "create_claim_schema", side_effect=fail):
                with self.assertRaises(RuntimeError):
                    MemoryStore(path)
            self.assertEqual(schema(), before)
            self.assertEqual(inspect(path)[0], 8)
            MemoryStore(path)
            self.assertEqual(inspect(path)[0], SCHEMA_VERSION)

    def test_single_use_link_and_derived_history_survive_wal_snapshot(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        other = ("discord", "123")
        with tempfile.TemporaryDirectory() as root:
            root = Path(root).resolve()
            original = root / "memory.sqlite3"
            store = MemoryStore(original)
            owner_person = store.enable(OWNER)
            separate_person = store.enable(other)
            self.assertNotEqual(owner_person, separate_person)
            store.put(OWNER, kind="ordinary", scope="person", summary="Goldaj habite à Strasbourg")
            store.put(other, kind="ordinary", scope="discord:1", summary="Goldaj n’habite pas à Strasbourg")
            code = store.begin_link(OWNER, target=other)
            barrier = Barrier(2)
            def redeem():
                barrier.wait(timeout=5)
                return store.complete_link(other, code)
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = [pool.submit(redeem) for _ in range(2)]
                self.assertEqual(sorted(f.result(timeout=10) for f in results), [False, True])
            self.assertEqual(store.account(other), owner_person)
            archive, restored = root / "snapshot.zip", root / "restored.sqlite3"
            with closing(sqlite3.connect(original)) as db:
                self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
                db.execute("BEGIN IMMEDIATE")
                db.execute("UPDATE memories SET summary='uncommitted synthetic' WHERE source_platform='discord'")
                # Backup while a write is open: copy only committed state.
                export_memory(original, archive)
                db.rollback()
            import_memory(archive, restored)
            reopened = MemoryStore(restored)
            self.assertEqual(reopened.account(OWNER), reopened.account(other))
            before = reopened.search_structured_global(query="Strasbourg", limit=1)
            self.assertEqual(before["structured_claims"]["groups"][0]["status"], "contested")
            self.assertTrue(reopened.unlink(other))
            self.assertNotEqual(reopened.account(OWNER), reopened.account(other))
            after = reopened.search_structured_global(query="Strasbourg", limit=1)
            self.assertEqual(after["structured_claims"]["groups"][0]["status"], "contested")
            own = reopened.list_for_account(OWNER)
            self.assertEqual(len(own), 1)
            self.assertFalse(reopened.delete_memory(other, own[0]["id"]))
            self.assertTrue(reopened.delete_memory(OWNER, own[0]["id"]))
            self.assertEqual(reopened.search_structured_global(query="Strasbourg", limit=1)
                             ["structured_claims"]["groups"][0]["status"], "candidate")
            self.assertEqual(store.search_structured_global(query="Strasbourg", limit=1)
                             ["structured_claims"]["groups"][0]["status"], "contested")
            blocked = root / "blocked.sqlite3"
            sidecar = blocked.with_name(blocked.name + "-wal")
            sidecar.write_bytes(b"synthetic stale sidecar")
            with self.assertRaises(FileExistsError):
                import_memory(archive, blocked)
            self.assertFalse(blocked.exists())
            self.assertEqual(sidecar.read_bytes(), b"synthetic stale sidecar")

    def test_unrelated_sqlite_with_jade_version_is_not_a_valid_backup(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root).resolve()
            original, archive = root / "foreign.sqlite3", root / "backup.zip"
            with closing(sqlite3.connect(original)) as db, db:
                db.execute("CREATE TABLE unrelated (id INTEGER PRIMARY KEY)")
                db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            with self.assertRaisesRegex(ValueError, "missing Jade memory schema"):
                export_memory(original, archive)
            self.assertFalse(archive.exists())
