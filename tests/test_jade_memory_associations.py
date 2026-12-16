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
    async def test_summary_recovers_original_turn_without_lexical_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            store.put(OWNER, kind="ordinary", scope="person",
                      summary="Héliotrope.", message_id="shared")
            store.append_conversation_turn(OWNER, "person", source_platform="mobile",
                message_id="shared", user_content="Nous irons à Kyoto.", assistant_content="Entendu.")
            store.put(OWNER, kind="ordinary", scope="discord:12",
                      summary="Ne pas confondre avec Oslo.", message_id="shared")
            direct, related, _ = retrieve(store, "Héliotrope ?", OWNER, "person")
            self.assertEqual(len(direct), 1)
            self.assertEqual(len(related), 1)
            self.assertIn("Kyoto", related[0]["summary"])
            self.assertEqual(related[0]["association"]["status"], "origine vérifiée")
            store.put(OWNER, kind="ordinary", scope="person",
                      summary="Conifère.", message_id="discord-voice-1")
            store.put(OWNER, kind="ordinary", scope="person",
                      summary="Ébauche.", message_id="discord-voice-1")
            self.assertFalse(retrieve(store, "Conifère ?", OWNER, "person")[1])

    async def test_natural_followup_orders_opinions_but_does_not_decide_for_jade(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            store.put(OWNER, kind="ordinary", scope="person", summary="Jade aime les pommes.", message_id="a")
            store.put(OWNER, kind="ordinary", scope="person", summary="Jade déteste les pommes.", message_id="b")
            store.append_conversation_turn(OWNER, "person", source_platform="mobile",
                message_id="topic", user_content="Parlons des pommes.", assistant_content="D'accord.")
            service = MemoryService(store, object())
            self.addAsyncCleanup(service.close)
            follow = Incoming("mobile", "Goldaj", "On en est où ?")
            context = await service.context_for(follow)
            self.assertIn("avis consignés", context)
            self.assertIn("versions en conflit", context)
            self.assertRegex(context, r"\+ → \d{4}-\d\d-\d\d −")
            self.assertLessEqual(len(context.encode()), 2700)
            old = next(r for r in context.rows if "aime les pommes" in r["summary"])
            self.assertTrue(store.delete_memory(OWNER, old["id"]))
            self.assertNotIn("avis consignés", await service.context_for(follow))

    async def test_platform_and_author_do_not_link_unrelated_topics_or_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            first, second = ("discord", "42"), ("discord", "73")
            for key, text in ((first, "Héliotrope sur la terrasse"), (second, "Train vers Lille")):
                store.enable(key)
                store.append_conversation_turn(key, "discord:7", source_platform="discord_voice",
                    message_id="turn-" + key[1], user_content="Alice (discord_voice): " + text,
                    assistant_content="Entendu.")
            direct, related, _ = retrieve(store, "HELIOTROPE ?", first, "discord:7")
            self.assertEqual(len(direct), 1)
            self.assertIn("terrasse", direct[0]["summary"])
            self.assertFalse(related)
            store.put(first, kind="ordinary", scope="discord:7", summary="Écureuil à Québec")
            self.assertTrue(store.search_global(query="ecureuil quebec", level="2")["items"])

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
