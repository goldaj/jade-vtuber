import asyncio
from dataclasses import replace
import unittest

from src.jade_runtime.body_contract import (BodyCommand, BodyObservations, BodyResult,
                                             R21_CAPABILITIES, dispatch_body)
from src.jade_runtime.config import Settings
from src.jade_runtime.intent_engine import INTENTS, voice_direction
from src.jade_runtime.live_config import LiveConfig
from src.jade_runtime.live_voice import FRIPONNE_PACE_PROMPT, LIVE_DELIVERY_PROMPT
from src.jade_runtime.voice_identity import (JADE_VOICE_IDENTITY, classic_voice,
                                               live_voice, live_intent_direction, VoiceCapabilities,
                                               resolve_voice, ClassicVoiceAdapter, LiveVoiceAdapter)


class IncarnationTests(unittest.IsolatedAsyncioTestCase):
    async def test_semantics_can_be_dispatched_without_a_renderer_specific_name(self):
        class Fake3D:
            body_version = 1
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
        self.assertEqual(R21_CAPABILITIES, {"intent", "reset", "gesture", "gaze", "posture"})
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
        with self.assertRaises(ValueError):
            observations.report({**value, "phase": "unavailable"})
        now[0] += 91
        self.assertEqual(observations.snapshot()["status"], "périmé")
        self.assertNotIn("visible", observations.snapshot())

    def test_switching_to_chat_retains_the_last_look_but_cannot_prolong_it(self):
        now = [1.]
        observations = BodyObservations(clock=lambda: now[0])
        event = dict(instance="body_test_instance", version=1, phase="idle", intent="neutral",
                     model="r21", visible=True)
        look = dict(outfit="green", hair="classic", shoes="winter", jewels="auto", local=False,
                    section="shoes", proposal=["shoes", "gothic"])
        observations.report(dict(event, sequence=1, wardrobe=look))
        now[0] += 5
        hidden = dict(event, model="unavailable", phase="unavailable", visible=False)
        observations.report(dict(hidden, sequence=2))
        self.assertEqual(observations.wardrobe()["status"], "dernier affichage")
        self.assertEqual(observations.wardrobe()["proposal"]["item"], "Bottines noires")
        now[0] += 82
        observations.report(dict(hidden, sequence=3))
        self.assertEqual(observations.wardrobe()["age_seconds"], 87)
        now[0] += 4
        self.assertEqual(observations.wardrobe(), {"status": "inconnu"})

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


    async def test_body_negotiation_failure_and_cancellation_never_replay(self):
        class Fake3D:
            body_version = 2
            capabilities = frozenset({"gaze"})
            calls = 0

            async def dispatch(self, command):
                self.calls += 1
                raise RuntimeError("renderer uncertain")

        backend = Fake3D()
        command = BodyCommand("gaze", "left")
        self.assertEqual((await dispatch_body(backend, command)).status, "refused")
        self.assertEqual(backend.calls, 0)
        backend.body_version = 1
        backend.capabilities = frozenset({"invented"})
        self.assertEqual((await dispatch_body(backend, command)).status, "refused")
        self.assertEqual(backend.calls, 0)
        backend.capabilities = frozenset({"gaze"})
        self.assertEqual((await dispatch_body(backend, command)).status, "unknown")
        self.assertEqual(backend.calls, 1)
        async def cancelled(command):
            raise asyncio.CancelledError
        backend.dispatch = cancelled
        with self.assertRaises(asyncio.CancelledError):
            await dispatch_body(backend, command)
        async def malformed(command):
            return {"status": "confirmed"}
        backend.dispatch = malformed
        self.assertEqual((await dispatch_body(backend, command)).status, "unknown")
        async def failed_validation(command):
            raise ValueError("renderer returned invalid data after action")
        backend.dispatch = failed_validation
        self.assertEqual((await dispatch_body(backend, command)).status, "unknown")
        with self.assertRaises(ValueError):
            BodyResult("confirmed", {"invalid": True})
        class BrokenDeclaration:
            body_version = 1
            @property
            def capabilities(self):
                raise OSError("renderer unavailable")
            async def dispatch(self, command):
                raise AssertionError("negotiation must fail before dispatch")
        self.assertEqual((await dispatch_body(BrokenDeclaration(), command)).status, "refused")

    def test_multiple_browser_states_never_imply_one_body(self):
        now = [100.0]
        observations = BodyObservations(clock=lambda: now[0])
        first = {"version": 1, "instance": "body_test_first", "sequence": 1,
                 "model": "r21", "phase": "started", "intent": "playful", "visible": True,
                 "capabilities": ["intent", "reset"]}
        second = {**first, "instance": "body_test_second", "model": "unavailable",
                  "phase": "unavailable", "intent": "neutral", "visible": False, "capabilities": []}
        self.assertEqual(observations.snapshot()["capabilities"], [])
        self.assertTrue(observations.report(first))
        self.assertEqual(observations.snapshot()["capabilities"], ["intent", "reset"])
        now[0] += 10
        self.assertTrue(observations.report(second))
        result = observations.snapshot()
        self.assertEqual((result["status"], result["fresh_instances"], result["visible_instances"]),
                         ("ambigu", 2, 1))
        self.assertNotIn("intent", result)
        self.assertNotIn("model", result)
        self.assertNotIn("body_test", repr(result))
        self.assertEqual(result["capabilities"], [])
        now[0] += 81
        self.assertEqual(observations.snapshot()["status"], "rapporté")
        self.assertEqual(observations.snapshot()["capabilities"], [])
        now[0] += 10
        self.assertEqual(observations.snapshot()["status"], "périmé")
        self.assertEqual(observations.snapshot()["capabilities"], [])

    def test_explicit_voice_adapter_replacement_and_no_implicit_downgrade(self):
        from dataclasses import dataclass

        @dataclass(frozen=True)
        class LocalBinding:
            identity: object
            capabilities: VoiceCapabilities
            intent: str

        class FakeLocal:
            profile_version = 1
            capabilities = VoiceCapabilities(True, True, False, False)
            seen = []

            def resolve(self, identity, intent):
                self.seen.append(intent)
                return LocalBinding(identity, self.capabilities, intent)

        fake = FakeLocal()
        for intent in INTENTS:
            binding = resolve_voice(fake, intent=intent, required=frozenset({"semantic_intent"}))
            self.assertIs(binding.identity, JADE_VOICE_IDENTITY)
            self.assertEqual(binding.intent, intent)
        self.assertEqual(set(fake.seen), INTENTS)
        calls = len(fake.seen)
        with self.assertRaises(ValueError):
            resolve_voice(fake, required=frozenset({"pitch"}))
        with self.assertRaises(ValueError):
            resolve_voice(fake, intent="unknown")
        with self.assertRaises(ValueError):
            resolve_voice(fake, identity=replace(JADE_VOICE_IDENTITY, version=2))
        fake.profile_version = True
        with self.assertRaises(ValueError):
            resolve_voice(fake)
        self.assertEqual(len(fake.seen), calls)
        fake.profile_version = 1
        fake.resolve = lambda identity, intent: LocalBinding(
            replace(identity, timbre="different"), fake.capabilities, intent)
        with self.assertRaises(ValueError):
            resolve_voice(fake)
        fake.resolve = lambda identity, intent: LocalBinding(
            identity, VoiceCapabilities(True, True, True, False), intent)
        with self.assertRaises(ValueError):
            resolve_voice(fake)
        with self.assertRaises(ValueError):
            VoiceCapabilities(1, True, False, False)

    def test_native_voice_resolutions_keep_existing_profiles(self):
        settings = Settings()
        classic = resolve_voice(ClassicVoiceAdapter(settings), intent="angry")
        self.assertEqual(classic, classic_voice(settings))
        self.assertEqual(classic.intent_direction("angry"), voice_direction("angry"))
        legacy = resolve_voice(ClassicVoiceAdapter(replace(settings, tts_model="tts-1")))
        self.assertFalse(legacy.capabilities.semantic_intent)
        self.assertEqual(legacy.intent_direction("angry"), "")
        live = resolve_voice(LiveVoiceAdapter("brise", "voice_fixture", "friponne"))
        self.assertEqual(live, live_voice("brise", "voice_fixture", "friponne"))
        self.assertNotIn("voice_fixture", repr(live.identity.public()))
        with self.assertRaises(ValueError):
            resolve_voice(LiveVoiceAdapter("brise", "", ""), required=frozenset({"pitch"}))


    def test_browser_capabilities_distinguish_disabled_visuals_and_legacy_clients(self):
        observations = BodyObservations(clock=lambda: 100.0)
        base = {"version": 1, "instance": "body_old_client", "sequence": 1,
                "model": "r21", "phase": "idle", "intent": "neutral", "visible": True}
        for caps in (None, ["movement"], ["intent", "intent"], [["intent"]], "intent"):
            with self.assertRaises(ValueError):
                observations.report({**base, "capabilities": caps})
        with self.assertRaises(ValueError):
            observations.report({**base, "model": "unavailable", "phase": "unavailable",
                                 "visible": False, "capabilities": ["reset"]})
        self.assertTrue(observations.report(base))
        self.assertEqual(observations.snapshot()["capability_status"], "inconnu")
        self.assertEqual(observations.snapshot()["capabilities"], [])
        fresh = BodyObservations(clock=lambda: 100.0)
        caps = ["reset"]
        self.assertTrue(fresh.report({**base, "capabilities": caps}))
        caps.append("intent")
        snap = fresh.snapshot()
        self.assertEqual(snap["capability_status"], "rapporté")
        self.assertEqual(snap["capabilities"], ["reset"])
        snap["capabilities"].append("intent")
        self.assertEqual(fresh.snapshot()["capabilities"], ["reset"])
