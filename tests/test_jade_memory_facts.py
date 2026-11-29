"""NRM-08/11: bounded typed recall, preserving uncertainty and source records."""
import json
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.memory_facts import annotate_search, preference_claim
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming

OWNER = ("microphone", "goldaj")
OTHER = ("discord", "123")


class FactProjectionTests(unittest.TestCase):
    def test_strict_claims_and_distinct_labels(self):
        self.assertEqual(preference_claim("Jade n’aime pas les pommes."),
                         ("jade", "les pommes", "negative"))
        self.assertEqual(preference_claim("Goldaj apprécie les pommes"),
                         ("goldaj", "les pommes", "positive"))
        for text in ("Jade aime les pommes ?", "Jade aime les pommes mais pas les poires",
                     "Jade aime les pommes ou les poires", "Jade aime ne pas courir",
                     "Jade n'aime plus les pommes", "Jade a dit : Jade aime les pommes",
                     "Il aime les pommes", "« Jade aime les pommes »",
                     "Jade aime les pommes depuis hier", "Jade préfère les pommes"):
            with self.subTest(text=text):
                self.assertIsNone(preference_claim(text))

    def test_exact_groups_keep_all_sources_and_conflicts(self):
        def row(id, summary, level="2"):
            return {"id": id, "summary": summary, "level": level,
                    "created_at": "2026-11-01T10:00:00+00:00"}
        rows = [row("a", "Jade adore les pommes"),
                row("b", "Jade aime les pommes"),
                row("c", "Jade déteste les pommes", "3"),
                row("d", "Goldaj aime les pommes"),
                row("e", "Jade aime les pommes", "1")]
        page = {"status": "ok", "items": rows, "next_cursor": 15}
        annotated = annotate_search(page)
        self.assertEqual(annotated["items"], rows)
        self.assertEqual(annotated["next_cursor"], 15)
        projection = annotated["structured_preferences"]
        self.assertEqual(projection["coverage"], "current_page_only")
        jade, goldaj = projection["groups"]
        self.assertEqual(jade["confidence"], "unverified")
        self.assertEqual(jade["status"], "contested")
        self.assertEqual([o["memory_id"] for o in jade["observations"]], ["a", "b", "c"])
        self.assertEqual(goldaj["status"], "candidate")
        self.assertEqual(len(goldaj["observations"]), 1)
        self.assertNotIn("structured_preferences", page)

    def test_no_claim_leaves_legacy_result_unchanged(self):
        for result in ({"status": "ok", "items": []},
                       {"status": "indisponible", "items": []}):
            self.assertIs(annotate_search(result), result)


class FactRecallIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_store_global_search_and_erasure(self):
        with tempfile.TemporaryDirectory() as root:
            store = MemoryStore(Path(root).resolve() / "memory.sqlite3")
            store.enable(OWNER)
            store.enable(OTHER)
            self.assertTrue(store.put(OWNER, kind="ordinary", scope="person",
                                      summary="Jade aime les pommes", message_id="a"))
            self.assertTrue(store.put(OTHER, kind="ordinary", scope="discord:1",
                                      summary="Jade déteste les pommes", message_id="b"))
            service = MemoryService(store, None)
            incoming = Incoming("mobile", "Goldaj", "Les pommes ?")
            raw = json.dumps({"query": "pommes", "level": "all", "kind": "all",
                              "cursor": 0, "limit": 15})
            result = await service._search_memory(incoming, raw)
            groups = result["structured_preferences"]["groups"]
            self.assertEqual(groups[0]["status"], "contested")
            foreign = next(i for i in result["items"] if i["summary"].startswith("Jade déteste"))
            self.assertTrue(store.delete_memory(OTHER, foreign["id"]))
            after = await service._search_memory(incoming, raw)
            group = after["structured_preferences"]["groups"][0]
            self.assertEqual(group["status"], "candidate")
            self.assertNotIn(foreign["id"], [o["memory_id"] for o in group["observations"]])
            await service.close()


    async def test_indexed_conflict_across_pages_retention_and_restart(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root).resolve() / "memory.sqlite3"
            store = MemoryStore(path)
            store.enable(OWNER)
            store.enable(OTHER)
            self.assertEqual(store.put_requested_ordinary(
                OWNER, scope="person", summary="Jade aime les pommes"), "created")
            self.assertEqual(store.put_requested_ordinary(
                OWNER, scope="person", summary="Jade aime les pommes"), "already_exists")
            self.assertTrue(store.put_self_core(
                OTHER, scope="discord:1", summary="Jade déteste les pommes"))
            store = MemoryStore(path)
            service = MemoryService(store, None)
            incoming = Incoming("mobile", "Goldaj", "Les pommes ?")
            raw = {"query": "pommes", "level": "all", "kind": "all", "cursor": 0, "limit": 1}

            async def recall(**overrides):
                result = await service._search_memory(incoming, json.dumps({**raw, **overrides}))
                return result["structured_preferences"]["groups"][0]["indexed_history"]

            history = await recall()
            self.assertEqual(history["status"], "contested")
            self.assertEqual({row["level"] for row in history["observations"]}, {"2", "3"})
            self.assertEqual(len(history["observations"]), 2)
            self.assertEqual((await recall(level="3"))["status"], "candidate")
            ordinary = next(row["memory_id"] for row in history["observations"] if row["level"] == "2")
            with store._db() as db:
                db.execute("UPDATE memories SET expires_at=? WHERE id=?",
                           ("2000-01-01T00:00:00+00:00", ordinary))
            self.assertEqual((await recall())["status"], "candidate")
            self.assertTrue(store.delete_memory(OWNER, ordinary))
            with store._db() as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM jade_preference_observations").fetchone()[0], 1)
            await service.close()
