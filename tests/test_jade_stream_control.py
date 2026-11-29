"""Owner-only Stream activation and fail-closed destination lifecycle."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.orchestrator import Runtime, BusyTurn
from src.jade_runtime.messages import Incoming
from src.jade_runtime.stream_control import StreamControl


class Bridge:
    def __init__(self):
        self.context = SimpleNamespace(channel_id=123, session_id="a" * 32)
        self.owner = 42
        self.transition = False
        self.pending = False
        self.discarded = 0
        self.live = SimpleNamespace(suspend_for_stream=AsyncMock(), playback_allowed=lambda: True)
    def set_stream_transition(self, enabled):
        self.transition = enabled
    def delivery_context(self):
        return self.context
    def stream_owner_candidate(self, context):
        return self.owner if context is self.context else None
    def stream_voice_pending(self):
        return self.pending
    def discard_stream_capture(self):
        self.discarded += 1


class StreamControlTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        async def deliver(reply):
            pass
        class Chat:
            async def complete(self, messages):
                return "ok"
        self.runtime = Runtime(Dialogue(Chat(), "Jade"), deliver, drop_classic_busy=True)
        await self.runtime.start()
        self.addAsyncCleanup(self.runtime.stop, graceful=False)
        self.bridge = Bridge()
        self.writer = SimpleNamespace(is_closing=lambda: False)
        self.client = SimpleNamespace(writer=self.writer, channel="mychannel")
        self.linked = True
        self.control = StreamControl(self.runtime, self.bridge, twitch_client=lambda: self.client,
                                     twitch_channel="mychannel", is_owner=lambda id: self.linked and id == 42)

    async def test_activation_does_not_change_live_preference_and_reconnection_suspends(self):
        self.assertEqual(self.control.status()["state"], "off")
        self.assertEqual((await self.control.set_enabled(True))["state"], "active")
        self.bridge.live.suspend_for_stream.assert_awaited_once()
        self.assertFalse(self.bridge.transition)
        self.client.writer = SimpleNamespace(is_closing=lambda: False)
        self.assertEqual(self.control.status()["state"], "suspended")
        self.client.writer = self.writer
        self.assertEqual(self.control.status()["state"], "suspended")
        with self.assertRaises(BusyTurn):
            await self.runtime.submit(Incoming("twitch", "Viewer", "salut", channel="mychannel"))
        self.assertEqual((await self.control.set_enabled(False))["state"], "off")
        self.assertEqual(self.bridge.discarded, 1)
        self.assertEqual((await self.control.set_enabled(True))["state"], "active")

    async def test_unlinked_owner_or_pending_voice_refuses_before_live_close(self):
        self.linked = False
        self.assertEqual((await self.control.set_enabled(True))["reason"], "owner_voice_required")
        self.linked = True
        self.bridge.pending = True
        self.assertEqual((await self.control.set_enabled(True))["reason"], "voice_busy")
        self.bridge.live.suspend_for_stream.assert_not_awaited()
        self.assertFalse(self.bridge.transition)

    async def test_owner_revocation_is_latched_and_unrelated_mobile_stays_available(self):
        await self.control.set_enabled(True)
        self.linked = False
        self.assertEqual(self.control.status()["state"], "suspended")
        self.linked = True
        self.assertEqual(self.control.status()["state"], "suspended")
        work = await self.runtime.submit(Incoming("mobile", "Owner", "privé", force_reply=True))
        await work.finished
        self.assertFalse(work.cancelled)
