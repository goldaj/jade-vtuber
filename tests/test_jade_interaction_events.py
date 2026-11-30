"""Schema v1, provenance and real runtime admission; no provider access."""
import asyncio
from dataclasses import FrozenInstanceError
import unittest

from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.interaction_events import (
    DeliveryEvidence, InteractionEvent, NativeLiveEvent, OperationResultEvent, ReplyEvent, PrivateImagePayload,
)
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
        with self.assertRaises(ValueError):
            ReplyEvent(interaction, reply, ("mobile_text", "mobile_text"))
        with self.assertRaises(ValueError):
            ReplyEvent(interaction, Reply(Incoming("twitch", "Viewer", "bonjour"), "wrong source"),
                       ("mobile_text",))
        with self.assertRaises(ValueError):
            ReplyEvent(interaction, Reply(message, "wrong sequence", diagnostic_sequence=12), ("mobile_text",))

    def test_private_image_is_a_reference_not_a_chat_message(self):
        import struct
        from src.jade_runtime.perception import private_image
        import base64
        import zlib
        def chunk(name, data):
            return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
        raw = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(b"\0\1\2\3")) + chunk(b"IEND", b""))
        media = private_image(base64.b64encode(raw).decode())
        source = Incoming("mobile", "Goldaj", "[image privée]")
        event = InteractionEvent(1, source, "operation", media)
        self.assertIs(event.media, media)
        self.assertIs(event.media.png, media.png)
        self.assertEqual(event.media.dimensions, (1, 1))
        self.assertEqual(event.modality, "image")
        self.assertNotIn(repr(media.png), repr(event))
        with self.assertRaises(ValueError):
            InteractionEvent(1, source, "message", media)
        with self.assertRaises(ValueError):
            InteractionEvent(1, Incoming("twitch", "Viewer", "image"), "operation", media)
        with self.assertRaises(ValueError):
            PrivateImagePayload(b"invalid")
        self.assertEqual(DeliveryEvidence(1, "server_write_completed", "mobile_text",
                                          "mobile_writer_drained").stage, "server_write_completed")
        with self.assertRaises(ValueError):
            DeliveryEvidence(1, "playback_completed", "mobile_audio", "mobile_writer_drained")

    def test_delivery_evidence_cannot_be_inferred_from_a_plan(self):
        evidence = DeliveryEvidence(3, "playback_completed", "discord_voice", "discord_audio_consumer")
        self.assertEqual(evidence.diagnostic_fields(), {
            "turn": 3, "destination": "discord_voice",
            "delivery_stage": "playback_completed", "evidence": "discord_audio_consumer"})
        for stage, destination, proof in (
            ("handoff_completed", "discord_voice", "discord_audio_consumer"),
            ("playback_completed", "mobile_audio", "discord_audio_consumer"),
            ("transport_accepted", "discord_text", "ffplay_exit_zero"),
        ):
            with self.assertRaises(ValueError):
                DeliveryEvidence(3, stage, destination, proof)

    def test_native_live_normalization_preserves_payload_and_rejects_bad_intervals(self):
        raw = {"type": "session.input_transcript.delta", "event_id": "one",
               "delta": "secret-transcript", "start_ms": 3, "end_ms": 5}
        native = NativeLiveEvent.from_provider(raw)
        self.assertIs(native.payload, raw)
        self.assertEqual(native.role, "user")
        self.assertNotIn(raw["delta"], repr(native))
        self.assertEqual(native.transcript_chunk(sequence=4, observed_at="stamp"), {
            "event_id": "one", "role": "user", "delta": raw["delta"],
            "start_ms": 3, "end_ms": 5, "seq": 4, "created_at": "stamp"})
        self.assertIsNone(NativeLiveEvent.from_provider({"type": "unknown"}))
        for bad in (dict(raw, end_ms=2), dict(raw, event_id=""), dict(raw, start_ms=True),
                    dict(raw, type=[]), dict(raw, type=None)):
            with self.assertRaises(ValueError):
                NativeLiveEvent.from_provider(bad)
        delegation = NativeLiveEvent.from_provider({
            "type": "session.delegation.created", "event_id": "two",
            "delegation": {"target": "client", "id": "safe"}, "offset_ms": 5})
        self.assertEqual(delegation.role, "")
        with self.assertRaises(ValueError):
            delegation.transcript_chunk(sequence=2, observed_at="stamp")

    def test_operation_result_stays_private_and_correlated(self):
        source = Incoming("mobile", "Owner", "demande")
        incoming = InteractionEvent(9, source, "operation")
        value = {"private": "do-not-log"}
        result = OperationResultEvent(incoming, value)
        self.assertIs(result.payload, value)
        self.assertEqual(result.sequence, 9)
        self.assertNotIn("do-not-log", repr(result))
        with self.assertRaises(ValueError):
            OperationResultEvent(InteractionEvent(9, source), value)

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
