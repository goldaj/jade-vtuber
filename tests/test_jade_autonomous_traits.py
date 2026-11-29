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
