"""Portable identity tests on synthetic profiles, no actual provider calls."""
import tempfile
import unittest
from pathlib import Path
from src.jade_runtime.cognitive_identity import CognitiveIdentity
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming
from src.jade_runtime.provider_contracts import describe_chat

class BackendA:
    async def complete(self, messages):
        self.input = messages
        return "[INTENT:neutral] Réponse A."

class BackendB:
    async def complete(self, messages):
        self.input = messages
        return "[INTENT:neutral] Réponse B."
    async def complete_stream(self, messages):
        self.input = messages
        yield "[INTENT:neutral] Réponse B."

class IdentityTests(unittest.IsolatedAsyncioTestCase):
    async def test_same_profile_on_two_providers_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.sqlite3"
            a = CognitiveIdentity(MemoryStore(path), "Jade : humour et curiosité.")
            version = a.snapshot().version
            for backend in (BackendA(), BackendB()):
                identity = CognitiveIdentity(MemoryStore(path), "Jade : humour et curiosité.")
                self.assertEqual(identity.snapshot().version, version)
                dialogue = Dialogue(backend, "Ce texte ne doit pas remplacer le profil.",
                                    identity=identity)
                await dialogue.respond(Incoming("mobile", "Goldaj", "Bonjour", force_reply=True))
                self.assertIn("Jade : humour et curiosité.", backend.input[0]["content"])
                self.assertNotIn("Ce texte ne doit pas", backend.input[0]["content"])
            self.assertFalse(describe_chat(BackendA()).streaming)
            self.assertTrue(describe_chat(BackendB()).streaming)
            self.assertFalse(describe_chat(BackendB()).tools)

    async def test_revisions_integrity_and_rollback_survive_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.sqlite3"
            original = CognitiveIdentity(MemoryStore(path), "Jade originale.")
            saved = original.export_profile()
            v1 = original.snapshot()
            updated = CognitiveIdentity(MemoryStore(path), "Jade révisée.")
            self.assertNotEqual(v1.version, updated.snapshot().version)
            v2 = updated.snapshot()
            bad = {**saved, "prompt": "Altéré"}
            with self.assertRaises(ValueError):
                updated.import_profile(bad)
            self.assertEqual(updated.snapshot(), v2)
            updated.activate_profile(v1.profile_id)
            self.assertEqual(CognitiveIdentity(MemoryStore(path), "Jade révisée.").snapshot(), v1)
            updated.activate_profile(v2.profile_id)
            restored = updated.import_profile(saved)
            self.assertEqual(restored.prompt, v1.prompt)
            self.assertEqual(len(updated.history()), 3)
            other = CognitiveIdentity(MemoryStore(Path(tmp) / "other.sqlite3"), "Autre.")
            self.assertEqual(other.import_profile(saved).prompt, v1.prompt)
