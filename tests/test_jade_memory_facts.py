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


    async def test_literal_facts_events_relations_and_historical_backfill(self):
        from src.jade_runtime.memory_facts import literal_claim
        with tempfile.TemporaryDirectory() as root:
            path = Path(root).resolve() / "memory.sqlite3"
            store = MemoryStore(path)
            store.enable(OWNER)
            store.enable(OTHER)
            for summary in ("Goldaj est né le 22 janvier 1992",
                            "Goldaj habite à Strasbourg",
                            "Goldaj travaille comme product owner",
                            "Goldaj est le frère de Laurent",
                            "Goldaj a visité Tokyo le 2014-05-01",
                            "Goldaj a visité Tokyo le 2015-05-01"):
                self.assertTrue(store.put(OWNER, kind="ordinary", scope="person", summary=summary))
            self.assertTrue(store.put(OTHER, kind="core_relationship", scope="discord:1",
                                      summary="Goldaj est né le 1993-01-22"))
            self.assertTrue(store.put_self_core(OWNER, summary="Jade est née le 2025-02-01"))
            for text in ("Goldaj est né le 31 février 1992", "Goldaj habite à Strasbourg ou Paris",
                         "Goldaj a visité Tokyo hier", "Goldaj est le frère de Laurent ?"):
                self.assertIsNone(literal_claim(text))
            for text in ("Goldaj est né le 22 janvier 1992", "Goldaj habite à Strasbourg",
                         "Goldaj travaille comme product owner", "Goldaj est le frère de Laurent",
                         "Goldaj a visité Tokyo le 2014-05-01"):
                self.assertIsNotNone(literal_claim(text))
            with store._db() as db:
                db.execute("DELETE FROM jade_literal_claims")
                before = db.execute("SELECT id,summary,created_at,expires_at FROM memories ORDER BY id").fetchall()
            # Simulate unindexed historical records, use small resumable batches.
            for source in ("memories", "jade_self_core"):
                after = ""
                while True:
                    batch = store.reindex_claims_batch(source=source, after=after, limit=2)
                    if batch["next_after"] is None:
                        break
                    after = batch["next_after"]
                store.reindex_claims_batch(source=source, limit=2)  # safe replay
            with store._db() as db:
                self.assertEqual(db.execute("SELECT count(*) FROM jade_literal_claims").fetchone()[0], 8)
                self.assertEqual(db.execute("SELECT id,summary,created_at,expires_at FROM memories ORDER BY id").fetchall(), before)
            result = store.search_structured_global(query="1992", limit=1)
            birth = result["structured_claims"]["groups"][0]
            self.assertEqual(birth["status"], "contested")
            self.assertEqual({x["value"] for x in birth["observations"]}, {"1992-01-22", "1993-01-22"})
            events = store.search_structured_global(query="Tokyo", limit=15)["structured_claims"]["groups"]
            self.assertEqual(len(events), 2)
            self.assertTrue(all(g["status"] == "candidate" for g in events))
            relation = store.search_structured_global(query="Laurent", limit=15)["structured_claims"]["groups"][0]
            self.assertEqual(relation["category"], "relation")
            conflicting = next(x["memory_id"] for x in birth["observations"] if x["value"] == "1993-01-22")
            self.assertTrue(store.delete_memory(OTHER, conflicting))
            updated = store.search_structured_global(query="1992", limit=1)["structured_claims"]["groups"][0]
            self.assertEqual(updated["status"], "candidate")
            self.assertNotIn(conflicting, str(updated))

    async def test_bounded_projection_keeps_known_conflicting_witnesses(self):
        with tempfile.TemporaryDirectory() as root:
            store = MemoryStore(Path(root).resolve() / "memory.sqlite3")
            store.enable(OWNER)
            for summary in ("Goldaj habite à Paris", "Goldaj n’habite pas à Paris",
                            "Goldaj habite à Lyon", "Goldaj habite à Lille",
                            "Goldaj habite à Nantes", "Goldaj habite à Nice",
                            "Goldaj habite à Metz", "Goldaj habite à Brest",
                            "Goldaj habite à Rouen", "Goldaj habite à Tours",
                            "Goldaj habite à Dijon"):
                self.assertTrue(store.put(OWNER, kind="ordinary", scope="person", summary=summary))
            group = store.search_structured_global(query="habite", limit=15)["structured_claims"]["groups"][0]
            self.assertEqual(group["status"], "contested")
            self.assertLessEqual(len(group["observations"]), 8)
            self.assertEqual({row["polarity"] for row in group["observations"] if row["value"] == "paris"},
                             {"positive", "negative"})
