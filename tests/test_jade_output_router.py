"""Pure matrix and actual Runtime plan ownership, no network."""
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock

from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming, Reply
from src.jade_runtime.orchestrator import Runtime
from src.jade_runtime.output import SpeechOutput
from src.jade_runtime.output_router import OutputRouter


class RouterMatrixTests(unittest.TestCase):
    def test_single_destination_and_private_presentation(self):
        options = dict(has_speech=True, audio_output="ffplay", discord_voice=True,
                       twitch_voice=True, twitch_text=True, discord_text=True,
                       local_http=True, mobile=True, avatar=True, vts=True)
        for platform, expected in (
                ("twitch", ("local_audio",)), ("discord", ("discord_text",)),
                ("discord_voice", ("discord_voice",)), ("console", ("local_audio",)),
                ("microphone", ("local_audio",)), ("local_http", ("local_http_text",)),
                ("mobile", ("mobile_text", "mobile_audio")), ("unknown", ())):
            with self.subTest(platform=platform):
                source = Incoming(platform, "Fixture", "bonjour", requested_speech=True)
                decision = OutputRouter.plan(Reply(source, "ok"), **options)
                self.assertEqual(decision.destinations, expected)
                self.assertIs(decision.source, source)
                self.assertEqual(decision.vts_speaking,
                                 platform in ("console", "microphone"))
                if platform in ("mobile", "local_http", "unknown"):
                    self.assertFalse(decision.avatar_intent)
                    self.assertFalse(decision.console_echo)
        dm = Incoming("discord", "Owner", "privé", private_channel=True)
        decision = OutputRouter.plan(Reply(dm, "ok"), **options)
        self.assertEqual(decision.destinations, ("discord_text",))
        self.assertFalse(decision.avatar_intent)
        self.assertFalse(decision.console_echo)

    def test_no_fallback_to_other_transport_or_implicit_tts(self):
        source = Incoming("twitch", "Viewer", "question")
        plan = OutputRouter.plan(Reply(source, "ok"), twitch_voice=True, twitch_text=True,
                                 discord_voice=True, has_speech=False)
        self.assertTrue(plan.twitch_oral_required)
        self.assertNotIn("twitch_text", plan.destinations)
        self.assertNotIn("discord_voice", plan.destinations)
        dm = Incoming("discord", "Owner", "private", private_channel=True)
        self.assertEqual(OutputRouter.plan(Reply(dm, "ok"), discord_voice=True).destinations, ())
        self.assertFalse(OutputRouter.public_subtitles(dm))
        self.assertFalse(OutputRouter.public_subtitles(Incoming("console", "Owner", "private")))
        self.assertTrue(OutputRouter.public_subtitles(source))


class RouterRuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_same_plan_is_used_by_callback_and_is_not_global(self):
        plans, delivered = [], []
        class Backend:
            async def complete(self, messages):
                return "ok"
        def plan(reply):
            decision = OutputRouter.plan(reply, mobile=True, local_http=True)
            plans.append(decision)
            return decision
        async def deliver(reply):
            self.assertTrue(runtime.current_valid())
            decision = runtime.current_output_plan()
            self.assertIs(decision.source, reply.source)
            delivered.append(decision)
        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver, max_generating=2, delivery_plan=plan)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        for platform in ("mobile", "local_http"):
            await runtime.submit(Incoming(platform, "Owner", "question", force_reply=True))
        await asyncio.wait_for(runtime.idle(), 2)
        self.assertEqual(len(plans), 2)
        self.assertEqual({id(p) for p in plans}, {id(p) for p in delivered})
        self.assertIsNone(runtime.current_output_plan())

    async def test_production_console_speech_has_no_implicit_discord_or_obs_output(self):
        class Player:
            mode = "ffplay"
            async def play(self, audio):
                self.text = path.read_text(encoding="utf-8")
        class Bridge:
            delivery_context = AsyncMock(side_effect=AssertionError("unexpected secondary lookup"))
            play_for_context = AsyncMock()
        player, bridge = Player(), Bridge()
        services = type("Services", (), {"synthesize_wav": AsyncMock(return_value=b"wave")})()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "subtitles.txt"
            output = SpeechOutput(services, player, path, secondary_player=bridge, strict_routes=True)
            self.assertTrue(await output.speak(Reply(Incoming("console", "Owner", "question"), "private")))
            self.assertEqual(player.text, "")
            bridge.delivery_context.assert_not_called()
            bridge.play_for_context.assert_not_awaited()


class DiscordAvatarPolicyTests(unittest.TestCase):
    def test_discord_avatar_only_during_stream(self):
        for platform in ("discord", "discord_voice"):
            reply = Reply(Incoming(platform, "Fixture", "bonjour"), "ok")
            for active in (False, True):
                plan = OutputRouter.plan(reply, avatar=True, vts=True, has_speech=True,
                    discord_voice=True, discord_text=True, stream_active=active)
                self.assertEqual(plan.avatar_intent, active)
                self.assertEqual(plan.vts_speaking, active and platform == "discord_voice")

    def test_private_dm_does_not_drive_public_avatar_even_during_stream(self):
        plan = OutputRouter.plan(Reply(Incoming("discord", "Owner", "privé",
            private_channel=True), "ok"), avatar=True, discord_text=True, stream_active=True)
        self.assertFalse(plan.avatar_intent)
        self.assertFalse(plan.vts_speaking)
