"""Stream delivery preserves origin and requires one exact voice destination."""
import asyncio
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import AsyncMock

from src.jade_runtime.messages import Incoming, Reply
from src.jade_runtime.output import SpeechOutput
from src.jade_runtime.output_router import OutputRouter
from src.jade_runtime.stream_sessions import StreamSessions


def fixture(platform="twitch"):
    registry = StreamSessions()
    transport = object()
    binding = registry.activate(twitch_channel="mychannel", discord_channel="123",
        voice_session="a" * 32, owner_speaker=42, transport=transport,
        transport_valid=lambda: True, voice_pending=lambda: False)
    if platform == "twitch":
        source = Incoming("twitch", "Viewer", "salut", channel="mychannel")
    elif platform == "discord_voice":
        source = Incoming("discord_voice", "Owner", "salut", channel="123",
                          speaker_id=42, voice_session_id="a" * 32)
    else:
        source = Incoming("discord", "Owner", "salut", channel="123", account_id="42")
    return registry, binding, Reply(replace(source, stream_session_id=binding.identifier), "ok")


class StreamRouteTests(unittest.TestCase):
    def test_exact_binding_never_falls_back_to_local_or_irc(self):
        for platform in ("twitch", "discord_voice", "discord"):
            _, binding, reply = fixture(platform)
            options = dict(has_speech=True, discord_voice=True, audio_output="ffplay",
                           twitch_voice=True, twitch_text=True, discord_text=True,
                           avatar=True, vts=True)
            unbound = OutputRouter.plan(reply, **options)
            self.assertEqual(unbound.destinations, ())
            self.assertFalse(unbound.avatar_intent)
            plan = OutputRouter.plan(reply, stream_binding=binding, **options)
            self.assertEqual(plan.destinations, ("discord_text",) if platform == "discord" else ("discord_voice",))
            self.assertTrue(plan.avatar_intent)
            self.assertEqual(plan.stream_voice_required, platform != "discord")
            if platform != "discord":
                unavailable = OutputRouter.plan(reply, stream_binding=binding,
                                                has_speech=False, discord_voice=True)
                self.assertEqual(unavailable.destinations, ())
                self.assertTrue(unavailable.stream_voice_required)


class StreamSpeechTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.registry, self.binding, self.reply = fixture()
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.player = type("Player", (), {"mode": "ffplay", "play": AsyncMock()})()
        self.bridge = type("Bridge", (), {
            "delivery_context_valid": lambda _, context: context is self.binding.transport,
            "play_for_context": AsyncMock(return_value=True)})()
        self.services = type("Speech", (), {"synthesize_wav": AsyncMock(return_value=b"wave")})()
        self.output = SpeechOutput(self.services, self.player, Path(folder.name) / "obs.txt",
                                   secondary_player=self.bridge, strict_routes=True)

    def valid(self):
        return self.registry.valid(self.binding)

    async def test_one_synthesis_and_one_bound_playback(self):
        observer = lambda *_: None
        self.assertTrue(await self.output.speak_stream(self.reply, self.binding,
                            valid=self.valid, observer=observer))
        self.services.synthesize_wav.assert_awaited_once_with("ok")
        self.bridge.play_for_context.assert_awaited_once_with(
            b"wave", self.binding.transport, observer=observer)
        self.player.play.assert_not_awaited()

    async def test_revocation_before_synthesis(self):
        self.registry.disable()
        with self.assertRaises(PermissionError):
            await self.output.speak_stream(self.reply, self.binding, valid=self.valid)
        self.services.synthesize_wav.assert_not_awaited()
        self.bridge.play_for_context.assert_not_awaited()

    async def test_revocation_during_playback_cancels_without_fallback(self):
        entered, cancelled = asyncio.Event(), asyncio.Event()
        async def play(*args):
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        self.bridge.play_for_context.side_effect = play
        task = asyncio.create_task(self.output.speak_stream(self.reply, self.binding,
                                                            valid=self.valid))
        await asyncio.wait_for(entered.wait(), 2)
        self.registry.disable()
        with self.assertRaises(PermissionError):
            await asyncio.wait_for(task, 2)
        self.assertTrue(cancelled.is_set())
        self.player.play.assert_not_awaited()
        self.services.synthesize_wav.assert_awaited_once()
