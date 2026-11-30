"""Persisted pace affects real classic synthesis parameters; no paid calls."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch

from src.jade_runtime.cognitive_identity import CognitiveIdentity
from src.jade_runtime.cognitive_feedback import supervised_pace, render_rules
from src.jade_runtime.config import Settings
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.openai_services import OpenAIServices
from src.jade_runtime.runtime_actions import RuntimeActions
from src.jade_runtime.voice_identity import classic_voice, live_intent_direction


class SupervisedPaceTests(unittest.IsolatedAsyncioTestCase):
    async def test_set_replace_undo_forget_pace_and_apply_classic_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(("microphone", "goldaj"))
            identity = CognitiveIdentity(store, "Jade.")
            actions = RuntimeActions(store, identity=identity)
            async def change(text, message_id, operation, value=""):
                return await actions.for_turn(Incoming("mobile", "Goldaj", text,
                    message_id=message_id))(json.dumps({"operation": operation,
                    "target": "debit.global", "value": value, "offset": 0}))

            config = Settings(tts_model="tts-1", tts_speed=1.25)
            client = Mock()
            client.audio.speech.create = AsyncMock(return_value=Mock(content=b"synthetic audio"))
            services = OpenAIServices(config, client=client)
            services.bind_supervised_identity(identity)
            await services.synthesize_speech("Bonjour.")
            self.assertEqual(client.audio.speech.create.call_args.kwargs["speed"], 1.25)
            result = await change("Je veux que tu parles systématiquement rapidement.", "one", "feedback_set", "rapide")
            self.assertEqual(result["status"], "enregistré")
            self.assertEqual(supervised_pace(identity.snapshot().rules), "rapide")
            await services.synthesize_speech("Bonjour.")
            self.assertEqual(client.audio.speech.create.call_args.kwargs["speed"], 1.5)
            identity2 = CognitiveIdentity(MemoryStore(store.path), "Jade.")
            self.assertEqual(supervised_pace(identity2.snapshot().rules), "rapide")
            self.assertIn("systématiquement rapidement", identity2.snapshot().style_prompt)
            self.assertIn("prioritaire", live_intent_direction("friponne", "neutral", pace="lent"))
            self.assertNotIn("rap god", live_intent_direction("friponne", "neutral", pace="lent"))
            result = await change("Non, j'aimerais plutôt que tu parles lentement.", "two", "feedback_set", "lent")
            self.assertEqual(result["status"], "enregistré")
            await services.synthesize_speech("Bonjour.")
            self.assertEqual(client.audio.speech.create.call_args.kwargs["speed"], 0.85)
            await change("Reviens au débit précédent.", "three", "feedback_undo")
            await services.synthesize_speech("Bonjour.")
            self.assertEqual(client.audio.speech.create.call_args.kwargs["speed"], 1.5)
            await change("Oublie mes corrections sur la vitesse.", "four", "feedback_forget")
            await services.synthesize_speech("Bonjour.")
            self.assertEqual(client.audio.speech.create.call_args.kwargs["speed"], 1.25)
            self.assertIn("reprendre le rythme", render_rules(identity.snapshot().rules, replacement=True))

    def test_numeric_pace_preserves_config_without_rule(self):
        settings = Settings(tts_speed=1.2)
        self.assertEqual(classic_voice(settings).speed, 1.2)
        self.assertEqual(classic_voice(settings, pace="rapide").speed, 1.5)
        self.assertEqual(classic_voice(settings, pace="normal").speed, 1.0)
