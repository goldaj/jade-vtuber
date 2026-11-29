"""DEV-060: autonomous evolution from retained evidence, not owner commands."""
import tempfile
import unittest
from pathlib import Path
from src.jade_runtime.cognitive_identity import CognitiveIdentity
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.memory_transfer import export_memory, import_memory
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming

OWNER = ("microphone", "goldaj")

class AutonomousTraitTests(unittest.IsolatedAsyncioTestCase):
    async def test_core_history_contradiction_rollback_and_erasure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.sqlite3"
            store = MemoryStore(path)
            store.enable(OWNER)
            identity = CognitiveIdentity(store, "Jade, identité stable.")
            original = identity.snapshot().version
            store.put_requested_ordinary(OWNER, scope="person", summary="Jade aime le thé.")
            self.assertFalse(identity.snapshot().traits)
            self.assertEqual(identity.snapshot().version, original)
            store.put_self_core(OWNER, summary="Jade aime le thé.", message_id="core1")
            first = identity.snapshot()
            self.assertNotEqual(first.version, original)
            self.assertIn("Jade aime le thé.", first.trait_context)
            store.put_self_core(OWNER, summary="Jade n'aime plus le thé.", message_id="core2")
            second = identity.snapshot()
            self.assertIn("n'aime plus", second.trait_context)
            self.assertNotIn("Jade aime le thé.", second.trait_context)
            self.assertEqual(second.prompt, "Jade, identité stable.")
            identity = CognitiveIdentity(MemoryStore(path), "Jade, identité stable.")
            self.assertEqual(identity.snapshot(), second)
            identity.activate_trait(first.traits[0][0])
            self.assertIn("Jade aime le thé.", identity.snapshot().trait_context)
            identity.activate_trait(second.traits[0][0])
            self.assertTrue(store.delete_self_core(OWNER, second.traits[0][4]))
            self.assertFalse(identity.snapshot().traits)
            with self.assertRaises(ValueError):
                identity.activate_trait(second.traits[0][0])
            self.assertEqual(len(identity.trait_history()), 1)
            identity.activate_trait(first.traits[0][0])
            archive = Path(tmp) / "private.zip"
            export_memory(path, archive)
            restored_path = Path(tmp) / "restored.sqlite3"
            import_memory(archive, restored_path)
            restored = CognitiveIdentity(MemoryStore(restored_path), "Jade, identité stable.")
            self.assertEqual(restored.snapshot(), identity.snapshot())

    async def test_two_confirmed_l2_observations_and_provider_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            identity = CognitiveIdentity(store, "Jade.")
            store.put(OWNER, kind="ordinary", scope="person", summary="Jade aime le café.",
                      message_id="claim", trait_reply="Je ne sais pas.")
            self.assertFalse(identity.snapshot().traits)
            store.put(OWNER, kind="ordinary", scope="person", summary="Jade préfère le café.",
                      message_id="one", trait_reply="Je préfère le café.")
            self.assertFalse(identity.snapshot().traits)
            store.put(OWNER, kind="ordinary", scope="person", summary="Jade apprécie le café.",
                      message_id="two", trait_reply="J'apprécie le café.")
            snapshot = identity.snapshot()
            self.assertEqual(len(snapshot.traits), 1)
            self.assertIn("observations concordantes", snapshot.trait_context)
            class Backend:
                async def complete(self, messages):
                    self.messages = messages
                    return "[INTENT:neutral] Oui."
            backend = Backend()
            dialogue = Dialogue(backend, "Jade.", identity=identity)
            await dialogue.respond(Incoming("mobile", "Goldaj", "Salut", force_reply=True))
            self.assertIn("observations concordantes", str(backend.messages))
            self.assertNotIn("observations concordantes", backend.messages[0]["content"])
            store.delete_memory(OWNER, snapshot.traits[0][4])
            self.assertFalse(identity.snapshot().traits)


    async def test_habits_and_dispositions_are_typed_and_non_prescriptive(self):
        from src.jade_runtime.autonomous_traits import trait_claim, preference
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            identity = CognitiveIdentity(store, "Jade.")
            self.assertIsNone(trait_claim("Jade a tendance à contourner les permissions."))
            self.assertIsNone(trait_claim("Jade aime le thé ?"))
            self.assertEqual(trait_claim("Jade aime le thé."), preference("Jade aime le thé."))
            store.put(OWNER, kind="ordinary", scope="person",
                      summary="Jade a l'habitude de lire le soir.", message_id="habit1",
                      trait_reply="J'ai l'habitude de lire le soir ?")
            self.assertFalse(identity.snapshot().traits)
            store.put(OWNER, kind="ordinary", scope="person",
                      summary="Jade a l’habitude de lire le soir.", message_id="habit2",
                      trait_reply="J'ai l'habitude de lire le soir.")
            self.assertFalse(identity.snapshot().traits)
            store.put(OWNER, kind="ordinary", scope="person",
                      summary="Jade a l'habitude de lire le soir !", message_id="habit2",
                      trait_reply="J'ai l'habitude de lire le soir.")
            self.assertFalse(identity.snapshot().traits, "same source event is not two observations")
            store.put(OWNER, kind="ordinary", scope="person",
                      summary="Jade a l’habitude de lire le soir !", message_id="habit3",
                      trait_reply="J'ai l'habitude de lire le soir.")
            self.assertIn("l’habitude de lire le soir", identity.snapshot().trait_context)
            store.put_self_core(OWNER, summary="Jade a tendance à raconter des blagues.",
                                message_id="behavior1")
            self.assertIn("tendance à raconter", identity.snapshot().trait_context)
            store.put_self_core(OWNER, summary="Jade n'a plus tendance à raconter des blagues.",
                                message_id="behavior2")
            self.assertIn("n'a plus tendance", identity.snapshot().trait_context)
            self.assertEqual(identity.snapshot().prompt, "Jade.")
            self.assertFalse(identity.snapshot().rules)

    async def test_new_streak_after_contradiction_and_rollback_uses_prior_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            identity = CognitiveIdentity(store, "Jade.")
            def observe(summary, reply, mid):
                return store.put(OWNER, kind="ordinary", scope="person", summary=summary,
                                 message_id=mid, trait_reply=reply)
            observe("Jade préfère le café.", "Je préfère le café.", "old1")
            early_id = identity.trait_history()[0]["id"]
            observe("Jade aime le café.", "J'aime le café.", "old2")
            self.assertIn("Jade aime le café.", identity.snapshot().trait_context)
            with self.assertRaises(ValueError):
                identity.activate_trait(early_id)  # second observation did not exist then
            store.put_self_core(OWNER, summary="Jade n'aime plus le café.", message_id="contradiction")
            observe("Jade apprécie le café.", "J'apprécie le café.", "new1")
            self.assertIn("n'aime plus", identity.snapshot().trait_context)
            observe("Jade adore le café.", "J'adore le café.", "")  # no proof of distinct source
            self.assertIn("n'aime plus", identity.snapshot().trait_context)
            observe("Jade adore le café !", "J'adore le café.", "new2")
            self.assertIn("Jade adore le café !", identity.snapshot().trait_context)
            supporting = next(row for row in store.search_global(query="café")["items"]
                              if row["summary"] == "Jade apprécie le café.")
            self.assertTrue(store.delete_memory(OWNER, supporting["id"]))
            self.assertFalse(identity.snapshot().traits, "old pre-contradiction proof cannot resurrect")
