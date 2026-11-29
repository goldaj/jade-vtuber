"""Explicit Stream association, common reservation and isolated history."""
import asyncio
import unittest
from dataclasses import replace

from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming
from src.jade_runtime.orchestrator import BusyTurn, Runtime
from src.jade_runtime.stream_sessions import StreamSessions, StreamUnavailable


def association(valid=lambda: True, pending=lambda: False):
    return dict(twitch_channel="mychannel", discord_channel="123",
                voice_session="a" * 32, owner_speaker=42, transport=object(),
                transport_valid=valid, voice_pending=pending)


def twitch(text="salut"):
    return Incoming("twitch", "Viewer", text, channel="mychannel", force_reply=True)


def voice(text="salut", **kwargs):
    return replace(Incoming("discord_voice", "Owner", text, channel="123",
        voice_session_id="a" * 32, speaker_id=42, force_reply=True), **kwargs)


class StreamSessionTests(unittest.TestCase):
    def test_explicit_binding_only_and_revocation_without_rebinding(self):
        state = StreamSessions()
        self.assertIsNone(state.admit(twitch()))
        available = True
        first = state.activate(**association(lambda: available))
        self.assertIs(state.admit(twitch()), first)
        self.assertIs(state.admit(voice()), first)
        self.assertIsNone(state.admit(Incoming("mobile", "Owner", "privé")))
        for source in (voice(speaker_id=99), voice(voice_session_id="b" * 32),
                       Incoming("discord", "Owner", "privé", channel="123",
                                account_id="42", private_channel=True)):
            with self.assertRaises(StreamUnavailable):
                state.admit(source)
        available = False
        self.assertFalse(state.valid(first))
        with self.assertRaises(StreamUnavailable):
            state.admit(twitch())
        state.disable()
        second = state.activate(**association())
        self.assertNotEqual(first.identifier, second.identifier)
        self.assertFalse(state.valid(first))

    def test_voice_capture_precedes_new_twitch_admission(self):
        pending = False
        state = StreamSessions()
        binding = state.activate(**association(pending=lambda: pending))
        pending = True
        with self.assertRaises(StreamUnavailable):
            state.admit(twitch())
        self.assertIs(state.admit(voice()), binding)


class StreamRuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_shared_classic_lane_until_delivery_and_shared_history(self):
        entered, release = asyncio.Event(), asyncio.Event()
        replies = []
        calls = []
        class Chat:
            async def complete(self, messages):
                calls.append(messages)
                return "réponse"
        async def deliver(reply):
            replies.append(reply.source)
            if reply.source.platform == "twitch":
                entered.set()
                await release.wait()
        dialogue = Dialogue(Chat(), "Jade")
        runtime = Runtime(dialogue, deliver, max_generating=2, drop_classic_busy=True)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        binding = runtime.activate_stream(**association())
        first = await runtime.submit(twitch("question du chat"))
        await asyncio.wait_for(entered.wait(), 2)
        self.assertTrue(runtime.classic_busy("discord_voice", "123"))
        with self.assertRaises(BusyTurn):
            await runtime.submit(voice("message pendant la réponse"))
        mobile = await runtime.submit(Incoming("mobile", "Owner", "indépendant", force_reply=True))
        await asyncio.wait_for(mobile.finished, 2)
        release.set()
        await asyncio.wait_for(first.finished, 2)
        second = await runtime.submit(voice("question suivante"))
        await asyncio.wait_for(second.finished, 2)
        self.assertEqual(first.message.history_key, second.message.history_key)
        self.assertEqual(first.message.history_key, binding.lane)
        self.assertEqual([x.platform for x in replies], ["twitch", "mobile", "discord_voice"])
        self.assertIn("Viewer (twitch): question du chat", str(calls[-1]))
        self.assertNotIn("indépendant", str(calls[-1]))
        self.assertNotIn("message pendant la réponse", str(calls[-1]))
        self.assertFalse(runtime.classic_busy("twitch", "mychannel"))

    async def test_revocation_cancels_work_and_rejects_spoofed_metadata(self):
        entered = asyncio.Event()
        class Chat:
            async def complete(self, messages):
                entered.set()
                await asyncio.Event().wait()
        delivered = []
        async def deliver(reply):
            delivered.append(reply)
        runtime = Runtime(Dialogue(Chat(), "Jade"), deliver, drop_classic_busy=True)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        binding = runtime.activate_stream(**association())
        with self.assertRaises(ValueError):
            await runtime.submit(replace(twitch(), stream_session_id=binding.identifier))
        work = await runtime.submit(twitch())
        await asyncio.wait_for(entered.wait(), 2)
        await asyncio.wait_for(runtime.disable_stream(), 2)
        self.assertTrue(work.cancelled)
        self.assertFalse(work.valid())
        self.assertTrue(work.finished.done())
        self.assertEqual(delivered, [])
        self.assertIsNone(runtime.stream_sessions.binding)
