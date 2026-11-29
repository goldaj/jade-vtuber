"""DEV-070/071: bounded retrieval against synthetic, scoped memories."""
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from src.jade_runtime.memory_associations import plan_recall, retrieve
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.messages import Incoming

OWNER = ("microphone", "goldaj")

class AssociationTests(unittest.IsolatedAsyncioTestCase):
    async def test_one_hop_association_and_forget(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            store.put(OWNER, kind="ordinary", scope="person", summary="Festival au glacier des Alpes, randonnée nocturne.")
            store.put(OWNER, kind="ordinary", scope="person", summary="Randonnée nocturne et refuge montagneux.")
            store.put(OWNER, kind="ordinary", scope="person", summary="Révision de la voiture et changement de pneus.")
            direct, related, anchors = retrieve(store, "Glacier ?", OWNER, "person")
            self.assertTrue(any("Festival" in x["summary"] for x in direct))
            self.assertTrue(any("refuge" in x["summary"] for x in related))
            self.assertTrue(all(x["association"]["status"] == "hypothèse" for x in related))
            self.assertFalse(any("pneus" in x["summary"] for x in direct + related))
            self.assertLessEqual(len(related), 4)
            self.assertLessEqual(len(direct + related), 8)
            service = MemoryService(store, object())
            incoming = Incoming("mobile", "Goldaj", "Glacier ?")
            context = await service.context_for(incoming)
            self.assertIn("association=hypothèse", context)
            self.assertLessEqual(len(context.encode("utf-8")), 2700)
            target = next(x for x in related if "refuge" in x["summary"])
            self.assertTrue(store.delete_memory(OWNER, target["id"]))
            self.assertNotIn("refuge", await service.context_for(incoming))
            self.assertEqual(await service.context_for(Incoming("mobile", "Goldaj", "Quel temps fait-il ?")), "")
            await service.close()

    async def test_allusion_uses_verified_recent_topic_not_other_account(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            store.enable(("discord", "1234"))
            store.put(OWNER, kind="ordinary", scope="person", summary="Le prototype robotique utilise un moteur asynchrone.")
            store.put(("discord", "1234"), kind="ordinary", scope="person", summary="La harpe irlandaise a été accordée.")
            store.append_conversation_turn(OWNER, "person", source_platform="mobile",
                message_id="one", user_content="Prototype robotique", assistant_content="Moteur asynchrone")
            store.append_conversation_turn(("discord", "1234"), "person", source_platform="discord",
                message_id="other", user_content="Harpe irlandaise", assistant_content="Accordée")
            direct, related, _ = retrieve(store, "On en parlait, tu t'en souviens ?", OWNER, "person")
            self.assertTrue(any("robotique" in x["summary"] for x in direct))
            self.assertFalse(any("harpe" in x["summary"] for x in direct + related))
            self.assertFalse(plan_recall("Bonjour Jade").query)
            self.assertEqual(retrieve(store, "Bonjour Jade", OWNER, "person")[0], [])

    async def test_expired_n1_cannot_return_even_before_periodic_purge(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            store.append_conversation_turn(OWNER, "person", source_platform="mobile",
                message_id="old", user_content="Quartz ancien", assistant_content="Quartz")
            with closing(sqlite3.connect(store.path)) as db, db:
                db.execute("UPDATE conversation_turns SET created_at='2000-01-01T00:00:00+00:00'")
            self.assertFalse(store.search_global(query="quartz")["items"])
            self.assertFalse(retrieve(store, "Quartz ?", OWNER, "person")[0])


    async def test_shared_source_verified_only_for_matching_account_and_bounded(self):
        from unittest.mock import patch
        other = ("discord", "1234")
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            store.enable(other)
            store.put(OWNER, kind="ordinary", scope="person",
                      summary="Glacier et randonnée nocturne.", message_id="shared")
            store.put(OWNER, kind="ordinary", scope="person",
                      summary="Randonnée nocturne au refuge.", message_id="shared")
            store.put(other, kind="ordinary", scope="person",
                      summary="Randonnée nocturne en forêt.", message_id="shared")
            direct, related, _ = retrieve(store, "Glacier ?", OWNER, "person")
            self.assertEqual(len(direct), 1)
            refuge = next(x for x in related if "refuge" in x["summary"])
            forest = next(x for x in related if "forêt" in x["summary"])
            self.assertEqual(refuge["association"]["status"], "origine vérifiée")
            self.assertEqual(forest["association"]["status"], "hypothèse")
            for i in range(6):
                store.put(OWNER, kind="ordinary", scope="person",
                          summary=f"Randonnée nocturne, étape numéro {i}.", message_id=f"related-{i}")
            direct, related, _ = retrieve(store, "Glacier ?", OWNER, "person")
            self.assertLessEqual(len(related), 4)
            self.assertLessEqual(len(direct + related), 8)
            self.assertEqual(len({x["id"] for x in direct + related}), len(direct + related))
            service = MemoryService(store, object())
            try:
                with patch.object(store, "search_global", side_effect=OSError("synthetic failure")):
                    self.assertEqual(await service.context_for(Incoming("mobile", "Goldaj", "Glacier ?")), "")
            finally:
                await service.close()
