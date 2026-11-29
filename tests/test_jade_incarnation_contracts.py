import unittest

from src.jade_runtime.body_contract import (BodyCommand, BodyObservations, BodyResult,
                                             R21_CAPABILITIES, dispatch_body)
from src.jade_runtime.config import Settings
from src.jade_runtime.intent_engine import INTENTS, voice_direction
from src.jade_runtime.live_config import LiveConfig
from src.jade_runtime.live_voice import FRIPONNE_PACE_PROMPT, LIVE_DELIVERY_PROMPT
from src.jade_runtime.voice_identity import (JADE_VOICE_IDENTITY, classic_voice,
                                               live_voice, live_intent_direction)


class IncarnationTests(unittest.IsolatedAsyncioTestCase):
    async def test_semantics_can_be_dispatched_without_a_renderer_specific_name(self):
        class Fake3D:
            capabilities = frozenset({"gaze", "intent"})
            def __init__(self):
                self.seen = []
            async def dispatch(self, command):
                self.seen.append(command)
                return BodyResult("accepted")
        adapter = Fake3D()
        self.assertEqual((await dispatch_body(adapter, BodyCommand("gaze", "left"))).status, "accepted")
        self.assertEqual((await dispatch_body(adapter, BodyCommand("movement", "stop"))).status, "unavailable")
        self.assertEqual(len(adapter.seen), 1)
        self.assertEqual(R21_CAPABILITIES, {"intent", "reset"})
        for intent in INTENTS:
            self.assertEqual(BodyCommand("intent", intent).payload()["value"], intent)
        for args in (("intent", "invented"), ("gaze", "shell"), ("unknown", "neutral")):
            with self.assertRaises(ValueError):
                BodyCommand(*args)

    def test_browser_observation_never_treated_as_permanent_truth(self):
        now = [100.0]
        observations = BodyObservations(clock=lambda: now[0])
        value = {"version": 1, "instance": "body_test_instance", "sequence": 1,
                 "model": "r21", "phase": "accepted", "intent": "playful", "visible": True}
        self.assertEqual(observations.snapshot()["status"], "inconnu")
        self.assertTrue(observations.report(value))
        self.assertEqual(observations.snapshot()["phase"], "accepted")
        self.assertFalse(observations.report(value))
        now[0] += .2
        self.assertTrue(observations.report({**value, "sequence": 2, "phase": "started"}))
        self.assertEqual(observations.snapshot()["phase"], "started")
        with self.assertRaises(ValueError):
            observations.report({**value, "model": "unavailable"})
        now[0] += 91
        self.assertEqual(observations.snapshot()["status"], "périmé")
        self.assertNotIn("visible", observations.snapshot())

    def test_voice_identity_separates_target_from_exact_native_mapping(self):
        settings = Settings()
        classic = classic_voice(settings)
        self.assertEqual((classic.voice, classic.speed, classic.pitch_semitones),
                         (settings.voice, settings.tts_speed, settings.tts_pitch_semitones))
        live = live_voice("brise", "", "")
        self.assertIs(classic.identity, live.identity)
        self.assertIs(live.identity, JADE_VOICE_IDENTITY)
        self.assertEqual(live.api_voice(), "brise")
        self.assertEqual(live.instruction_sections(), ["Jeu et débit\n" + LIVE_DELIVERY_PROMPT])
        self.assertFalse(live.capabilities.pitch)
        config = LiveConfig()
        self.assertEqual(config.session_config()["audio"]["output"]["voice"], "brise")
        self.assertEqual(live_intent_direction("friponne", "neutral"), FRIPONNE_PACE_PROMPT)
        for intent in INTENTS:
            self.assertEqual(live_intent_direction("", intent), voice_direction(intent))
        # A custom voice ID belongs to an adapter, never to the portable profile.
        custom = live_voice("brise", "voice_fixture", "friponne")
        self.assertEqual(custom.api_voice(), {"id": "voice_fixture"})
        self.assertNotIn("voice_fixture", repr(custom.identity.public()))
