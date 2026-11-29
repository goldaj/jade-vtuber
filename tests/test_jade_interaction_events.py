"""Schema v1, provenance and real runtime admission; no provider access."""
import asyncio
from dataclasses import FrozenInstanceError
import unittest

from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.interaction_events import InteractionEvent, ReplyEvent
from src.jade_runtime.messages import Incoming, Reply
from src.jade_runtime.orchestrator import BusyTurn, Runtime, Work
from src.jade_runtime.turn_arbitration import ArbitratingQueue


class InteractionEventTests(unittest.TestCase):
    def test_origin_conversation_and_admission_are_distinct(self):
        conv = "dc-" + "a" * 32
        text = Incoming("discord", "Viewer", "bonjour", channel="room", conversation_id=conv)
        voice = Incoming("discord_voice", "Owner", "réponse", channel="room",
                         conversation_id=conv, voice_session_id="a" * 16)
        a, b = InteractionEvent(1, text), InteractionEvent(2, voice)
        self.assertNotEqual(a.origin_key, b.origin_key)
        self.assertNotEqual(a.transport_session, b.transport_session)
        self.assertEqual(a.conversation_key, b.conversation_key)
        self.assertEqual(a.admission_lane, b.admission_lane)
        self.assertEqual(b.modality, "voice")
        self.assertIs(b.payload, voice)
        self.assertEqual(a.schema_version, 1)
        self.assertEqual(b.sequence, 2)

    def test_no_identity_inference_or_content_in_repr(self):
        source = Incoming("twitch", "Goldaj", "private-marker", channel="stream", account_id="42",
                          observed_at="2026-11-29T19:00:00+01:00")
        event = InteractionEvent(7, source)
        self.assertEqual(event.audience_hint, "public_chat")
        self.assertEqual(event.payload.account_id, "42")
        self.assertNotIn("private-marker", repr(event))
        self.assertNotIn("private-marker", repr(Work(source, turn=7)))
        self.assertEqual(event.observed_at, "2026-11-29T18:00:00.000000+00:00")
        with self.assertRaises(FrozenInstanceError):
            event.sequence = 9

    def test_audience_hint_is_conservative(self):
        dm = Incoming("discord", "Owner", "bonjour", private_channel=True)
        for platform in ("mobile", "local_http", "microphone", "console"):
            self.assertEqual(InteractionEvent(1, Incoming(platform, "Owner", "bonjour")).audience_hint,
                             "private_origin")
        self.assertEqual(InteractionEvent(1, dm).audience_hint, "private_origin")
        self.assertEqual(InteractionEvent(1, dm, "operation").audience_hint, "internal")
        unknown = Incoming("new_transport", "Viewer", "bonjour", observed_at=None)
        self.assertEqual(InteractionEvent(1, unknown).audience_hint, "unknown")
        self.assertIsNone(InteractionEvent(1, unknown).observed_at)
        with self.assertRaises(ValueError):
            InteractionEvent(1, dm, "unrecognized")
        with self.assertRaises(ValueError):
            InteractionEvent(True, dm)

    def test_reply_plan_is_correlated_not_delivery_proof(self):
        message = Incoming("mobile", "Owner", "privé")
        interaction = InteractionEvent(11, message)
        reply = Reply(message, "confidential-answer")
        plan = ReplyEvent(interaction, reply, ("mobile_text",))
        self.assertEqual(plan.sequence, 11)
        self.assertEqual(plan.status, "planned_not_confirmed")
        self.assertIs(plan.payload, reply)
        self.assertIs(plan.interaction.payload, message)
        self.assertNotIn("confidential-answer", repr(plan))
        self.assertEqual(plan.destinations, ("mobile_text",))
        with self.assertRaises(ValueError):
            ReplyEvent(InteractionEvent(11, message, "operation"), reply, ("mobile_text",))
        with self.assertRaises(ValueError):
            ReplyEvent(interaction, reply, ["mobile_text"])

    def test_queue_keeps_independent_origins_and_shared_discord_history(self):
        queue = ArbitratingQueue()
        conv = "dc-" + "b" * 32
        work = [
            Work(Incoming("discord", "A", "first", conversation_id=conv), turn=1),
            Work(Incoming("discord_voice", "B", "second", conversation_id=conv), turn=2),
            Work(Incoming("twitch", "C", "third"), turn=3),
            Work(Incoming("mobile", "D", "fourth"), turn=4),
        ]
        for item in work:
            queue.put_nowait(item)
        self.assertEqual([x.turn for x in queue.heads()], [1, 3, 4])


class RuntimeInteractionTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_admission_preserves_source_and_ignores_busy_classic(self):
        entered, release = asyncio.Event(), asyncio.Event()
        replies = []
        class Backend:
            async def complete(self, messages):
                entered.set()
                await release.wait()
                return "réponse"
        async def deliver(reply):
            replies.append(reply.source)
        plans = []
        def plan(reply):
            plans.append(reply.source)
            return ["local_audio"]
        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver,
                          delivery_plan=plan, drop_classic_busy=True)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        source = Incoming("twitch", "Viewer", "question", channel="stream", force_reply=True)
        work = await runtime.submit(source)
        await asyncio.wait_for(entered.wait(), 2)
        self.assertIs(work.interaction.payload, source)
        self.assertEqual(work.interaction.sequence, work.turn)
        self.assertEqual(work.interaction.admission_lane, ("twitch", "stream"))
        self.assertTrue(runtime.classic_busy("twitch", "stream"))
        with self.assertRaises(BusyTurn):
            await runtime.submit(Incoming("twitch", "Other", "ignored", channel="stream"))
        release.set()
        await asyncio.wait_for(work.finished, 2)
        self.assertEqual(replies, [source])
        self.assertEqual(plans, [source])
        self.assertFalse(runtime.classic_busy("twitch", "stream"))
