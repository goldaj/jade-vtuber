"""Offline end-to-end Live wiring with real Runtime, usage records and tools."""
import asyncio
from contextlib import asynccontextmanager, contextmanager
from dataclasses import replace
import json
from pathlib import Path
import re
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import sqlite3

from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime import intent_engine
from src.jade_runtime.documents import DocumentService
from src.jade_runtime.live_config import DECISION_QUESTION, LiveConfig
from src.jade_runtime.live_voice import FRIPONNE_PACE_PROMPT
from src.jade_runtime.live_sessions import LiveSessionError
from src.jade_runtime.live_runtime import create_mobile_live
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.orchestrator import Runtime
from src.jade_runtime.turn_metrics import record_model_usage


SDP = "v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\na=fingerprint:sha-256 00:11\r\na=ice-ufrag:test\r\n"
OWNER = ("microphone", "goldaj")


class FakeChannel:
    def __init__(self):
        self.events = asyncio.Queue()
        self.sent = []
        self.sequence = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        return await self.events.get()

    async def send(self, event):
        self.sent.append(event)
        self.sequence += 1
        if event["type"] == "session.close":
            await self.events.put({"type": "session.closed", "event_id": "closed-" + str(self.sequence),
                "reason": "client_request", "usage": {"seconds": 3, "active_seconds": 3, "paused_seconds": 0}})
        elif event["type"] == "session.commentary.append":
            # Simulated native provider rendering, not a second Jade TTS path.
            await self.events.put({"type": "session.commentary.appended", "event_id": "ack-" + str(self.sequence),
                                   "client_event_id": event["event_id"]})
            await self.events.put({"type": "session.output_transcript.delta",
                "event_id": "output-" + str(self.sequence), "delta": event["content"],
                "start_ms": 1200 + self.sequence * 200, "end_ms": 1400 + self.sequence * 200})

    async def close(self):
        pass


class FakeProvider:
    def __init__(self):
        self.created = []
        self.channels = {}

    async def create_session(self, sdp, session_config):
        self.created.append(session_config)
        ident = "provider_session_" + str(len(self.created))
        self.channels[ident] = FakeChannel()
        return {"session_id": ident, "sdp": SDP, "expires_at": None}

    @asynccontextmanager
    async def attach(self, session_id):
        channel = self.channels[session_id]
        await channel.events.put({"type": "session.started", "event_id": "started-" + session_id})
        try:
            yield channel
        finally:
            await channel.close()


class Model:
    def __init__(self):
        self.requests = []
        self.visual_requests = []

    async def select_live_expression(self, context):
        self.visual_requests.append(context)
        return {"intent": "tender", "variant": None}

    async def complete(self, messages):
        self.requests.append(messages)
        record_model_usage(150, 30)
        return "[INTENT:curious] Je peux reprendre notre projet."

    async def complete_with_tools(self, messages, action):
        if "Prépare les notes" not in messages[-1]["content"]:
            return await self.complete(messages)
        self.requests.append(messages)
        record_model_usage(180, 40)
        await action.create_document(json.dumps({"filename": "projet.txt", "content": "Notre monde se nomme Sora."}))
        action.used = True
        await action(json.dumps({"kind": "ordinary", "summary": "Le monde du projet se nomme Sora.",
                                 "significance": "Repère choisi par Jade."}))
        return "[INTENT:excited] Les notes du monde Sora sont prêtes."


async def eventually(predicate, timeout=2):
    async def wait():
        while not predicate():
            await asyncio.sleep(.002)
    await asyncio.wait_for(wait(), timeout)


class LiveRuntimeIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.model = Model()
        self.store = MemoryStore(root / "memory.sqlite3")
        self.store.enable(OWNER)
        self.memory = MemoryService(self.store, self.model)
        self.documents = DocumentService(root / "documents", memory_store=self.store, access_mode="owner")
        self.classic = []

        async def on_reply(reply):
            self.classic.append(reply)

        self.runtime = Runtime(Dialogue(self.model, "Tu es Jade."), on_reply,
                               memory_service=self.memory, document_service=self.documents)
        await self.runtime.start()
        config = LiveConfig(max_session_seconds=30,
            usage_db_path=str(root / "usage.sqlite3"), session_db_path=str(root / "sessions.sqlite3"),
            close_timeout_seconds=1)
        self.provider = FakeProvider()
        self.manager = await create_mobile_live(self.runtime,
            SimpleNamespace(live=config, api_key=""), provider=self.provider, provider_authorized=True)
        self.ledger = self.manager.usage
        self.bridge = self.manager.bridge
        self.bridge.fragment_wait_seconds = 0
        await self.manager.set_mode("Goldaj", "live", 0)
        self.client, self.thread = "client_live_0001", "thread_live_0001"
        armed = await self.manager.arm("Goldaj", self.client, self.thread)
        self.lease = armed["lease_id"]
        self.subscription, self.control = await self.manager.subscribe("Goldaj", self.client, self.lease)
        self.opened = await self.manager.create_session("Goldaj", self.client, self.thread,
            self.lease, "request_live_0001", SDP)
        self.handle = self.opened["session_id"]
        self.channel = self.provider.channels["provider_session_1"]
        await eventually(lambda: self.manager._sessions[self.handle].started.is_set())

    async def asyncTearDown(self):
        await self.manager.stop()
        await self.bridge.close()
        await self.runtime.stop(graceful=False, timeout=1)
        await self.memory.close()
        await self.documents.close()
        self.temp.cleanup()

    async def test_captions_keep_up_while_live_journal_is_blocked(self):
        # The audio bypasses Jade over WebRTC. The phone must receive *all*
        # progressive snapshots while even the first SQLite write is pending.
        blocked = threading.Event()
        resume = threading.Event()
        connect = self.bridge.journal._db

        @contextmanager
        def slow_disk():
            blocked.set()
            if not resume.wait(8):
                raise TimeoutError("test disk was never released")
            with connect() as db:
                yield db

        async def receive():
            while True:
                event = await self.control.get()
                if event["type"] == "transcript":
                    return event

        chunks = ("[INTENT:happy] Un", " petit", " bonjour", " à toi.")
        first = {"type": "session.output_transcript.delta", "event_id": "part-0",
                 "delta": chunks[0], "start_ms": 0, "end_ms": 200}
        with patch.object(self.bridge.journal, "_db", side_effect=slow_disk):
            try:
                await self.channel.events.put(first)
                self.assertTrue(await asyncio.to_thread(blocked.wait, 3))
                await self.channel.events.put(first)  # retransmission
                for index, chunk in enumerate(chunks[1:], 1):
                    await self.channel.events.put(dict(first, event_id=f"part-{index}",
                        delta=chunk, start_ms=index * 200, end_ms=index * 200 + 200))
                for i, expected in enumerate(("Un", "Un petit", "Un petit bonjour", "Un petit bonjour à toi.")):
                    snapshot = await asyncio.wait_for(receive(), 1)
                    self.assertEqual(snapshot["session_id"], self.handle)
                    self.assertEqual(snapshot["segments"][-1]["text"], expected)
                    self.assertEqual(snapshot["segments"][-1]["end_ms"], (i + 1) * 200)
                self.assertFalse(resume.is_set())
            finally:
                resume.set()
        await self.manager.stop_owner("Goldaj", "off")
        await self.bridge.close()
        with connect() as db:
            rows = db.execute("SELECT delta FROM live_events ORDER BY seq").fetchall()
        self.assertEqual([r[0] for r in rows], list(chunks))

    async def test_delegation_waits_for_durable_input_without_holding_subtitles(self):
        started, release = threading.Event(), threading.Event()
        write = self.bridge.journal.append_events

        def slow_write(*args, **kwargs):
            started.set()
            if not release.wait(8):
                raise TimeoutError("test disk was never released")
            return write(*args, **kwargs)

        with patch.object(self.bridge.journal, "append_events", side_effect=slow_write):
            try:
                await self.channel.events.put({"type": "session.input_transcript.delta", "event_id": "u",
                    "delta": "Et toi ?", "start_ms": 0, "end_ms": 400})
                self.assertTrue(await asyncio.to_thread(started.wait, 3))
                await self.channel.events.put({"type": "session.delegation.created", "event_id": "d",
                    "offset_ms": 400, "delegation": {"id": "test1", "target": "client"}})
                await self.channel.events.put({"type": "session.output_transcript.delta", "event_id": "a",
                    "delta": "Un instant.", "start_ms": 600, "end_ms": 900})
                async with asyncio.timeout(2):
                    while True:
                        event = await self.control.get()
                        if event["type"] == "transcript" and event["segments"][-1]["role"] == "assistant":
                            break
                self.assertEqual(event["segments"][-1]["text"], "Un instant.")
                self.assertFalse(self.channel.sent)
                self.assertFalse(self.model.requests)
            finally:
                release.set()
            await eventually(lambda: self.model.requests, timeout=5)
        self.assertEqual(len(self.model.requests), 1)

    async def test_slow_usage_sample_does_not_block_phone_transcript(self):
        entered, release = asyncio.Event(), asyncio.Event()
        observe = self.manager._observe_usage

        async def hold_progress(method, *args, **kwargs):
            if method == "update_usage" and not kwargs.get("final"):
                entered.set()
                await release.wait()
            return await observe(method, *args, **kwargs)

        with patch.object(self.manager, "_observe_usage", hold_progress):
            try:
                await self.channel.events.put({"type": "session.usage.updated", "event_id": "sample",
                    "usage": {"seconds": 1}})
                await asyncio.wait_for(entered.wait(), 2)
                await self.channel.events.put({"type": "session.output_transcript.delta", "event_id": "a",
                    "delta": "La suite.", "start_ms": 800, "end_ms": 1200})
                async with asyncio.timeout(2):
                    while (event := await self.control.get())["type"] != "transcript":
                        pass
                self.assertEqual(event["segments"][-1]["text"], "La suite.")
            finally:
                release.set()
        await self.manager.stop_owner("Goldaj", "off")
        reservation = self.manager._sessions[self.handle].reservation_id
        self.assertEqual(self.ledger.reservation(reservation)["state"], "closed")

    async def test_native_mobile_publishes_llm_choice_on_the_phone_control_channel(self):
        self.assertTrue((await self.manager.capabilities("Goldaj"))["visual_intent_sync"])
        await self.channel.events.put({"type": "session.input_transcript.delta", "event_id": "input-1",
            "delta": "Et toi ?", "start_ms": 0, "end_ms": 400})
        await self.channel.events.put({"type": "session.output_transcript.delta", "event_id": "output-1",
            "delta": "Je suis là.", "start_ms": 700, "end_ms": 1100})
        async def next_event(kind):
            while True:
                event = await self.control.get()
                if event["type"] == kind:
                    return event
        pending = await asyncio.wait_for(next_event("intent_pending"), 3)
        choice = await asyncio.wait_for(next_event("intent"), 3)
        self.assertEqual(choice["intent"], "tender")
        self.assertEqual(choice["turn_id"], pending["turn_id"])
        self.assertEqual(choice["session_id"], self.handle)
        self.assertEqual(len(self.model.visual_requests), 1)
        self.assertEqual(self.model.visual_requests[0][-1]["text"], "Je suis là.")

    async def test_native_mobile_decisions_reaches_phone_before_the_first_assistant_fragment(self):
        source_id = "early-input"
        self.assertIn("triggers", self.provider.created[-1])
        await self.channel.events.put({"type": "session.input_transcript.delta", "event_id": source_id,
            "delta": "Tu ne devineras jamais !", "start_ms": 0, "end_ms": 400})
        await self.channel.events.put({
            "type": "decision.event", "event_id": "early-decision",
            "delegation_id": None, "trigger_id": "trigger-early",
            "source_event_type": "session.input_transcript.delta", "source_event_id": source_id,
            "event": {"type": "decision.completed", "decision": {"answers": [
                {"type": "choice", "name": "jade_side", "choice": "left"},
                {"type": "choice", "name": DECISION_QUESTION, "choice": "surprised"},
                {"type": "choice", "name": "jade_gesture", "choice": "offer_palm"},
            ]}},
        })

        async def next_choice():
            while True:
                event = await self.control.get()
                if event["type"] == "intent":
                    return event

        choice = await asyncio.wait_for(next_choice(), 5)
        self.assertEqual(choice["intent"], "surprised")
        self.assertEqual(choice["gesture"], {"value": "offer_palm", "side": "left"})
        self.assertEqual(choice["session_id"], self.handle)
        self.assertNotIn("variant", choice)
        self.assertEqual(self.model.visual_requests, [])
        self.assertEqual(self.channel.sent, [])

    async def test_provider_to_tools_to_chat_and_memory_then_classic(self):
        transcript = {"type": "session.input_transcript.delta", "event_id": "input-1",
            "delta": "Prépare les notes de notre monde Sora.", "start_ms": 0, "end_ms": 1000}
        delegation = {"type": "session.delegation.created", "event_id": "delegation-event-1", "offset_ms": 1000,
            "delegation": {"id": "delegate1", "type": "delegation", "target": "client"}}
        await self.channel.events.put(transcript)
        await self.channel.events.put(delegation)
        await self.channel.events.put(delegation)  # Replayed sideband event.
        # This path commits real tool, memory and journal writes before projecting the reply.
        await eventually(lambda: any(e["type"] == "session.commentary.append" for e in self.channel.sent),
                         timeout=5)
        await eventually(lambda: not self.manager._sessions[self.handle].pending_delegations)
        await eventually(lambda: any(len(state.chunks) > 1 for state in self.bridge.sessions.values()))
        self.assertEqual(self.classic, [])
        self.assertEqual(len(self.model.requests), 1)
        self.assertEqual(len(self.store.list_for_account(OWNER)), 1)
        self.assertEqual(len(list(self.documents.store.directory.glob("*.bin"))), 1)
        projected = []
        while not self.control.empty():
            projected.append(self.control.get_nowait())
        attachments = [event for event in projected if event["type"] == "attachments"]
        self.assertEqual(len(attachments), 1)
        self.assertEqual(attachments[0]["session_id"], self.handle)
        self.assertTrue(any(e["type"] == "transcript" for e in projected))
        self.assertNotIn("provider_session_1", str(projected))
        snapshot = self.ledger.snapshot()
        self.assertGreaterEqual(snapshot["monthly"]["unpriced_records"], 1)
        self.assertNotIn("daily", snapshot)
        self.assertNotIn("remaining_usd", snapshot)

        await self.manager.close("Goldaj", self.client, self.lease, reason="text_selected")
        await eventually(lambda: self.manager._sessions[self.handle].closed.is_set())
        if self.bridge._flush_tasks:
            await asyncio.gather(*self.bridge._flush_tasks)
        history = self.store.recent_conversation_turns(OWNER, "person")
        self.assertIn("Prépare les notes", str(history))
        self.assertIn("Les notes du monde Sora", str(history))
        self.assertIn("interrompue", str(history))
        incoming = Incoming("mobile", "Goldaj", "Résume notre projet.", channel=self.thread,
                            message_id="classic-after-live", force_reply=True)
        reply = asyncio.get_running_loop().create_future()
        await self.runtime.submit(incoming, result=reply)
        await reply
        await self.runtime.idle()
        self.assertEqual(len(self.classic), 1)
        self.assertIn("Les notes du monde Sora", str(self.model.requests[-1]))
        self.assertEqual(self.manager.snapshot("Goldaj")["lease_state"], "closed")
        self.assertEqual(sum(e["type"] == "session.close" for e in self.channel.sent), 1)

    async def test_resumed_mobile_voice_knows_its_catalogue_despite_a_stale_spoken_answer(self):
        stale = "Mes cinq expressions sont playful, technical, happy, angry et neutral."
        for role, content, start in (("input", "Quelles sont tes expressions ?", 0),
                                     ("output", stale, 500)):
            await self.channel.events.put({"type": f"session.{role}_transcript.delta",
                "event_id": f"previous-{role}", "delta": content,
                "start_ms": start, "end_ms": start + 300})
        await eventually(lambda: any(len(s.chunks) == 2 for s in self.bridge.sessions.values()))
        await self.manager.close("Goldaj", self.client, self.lease, reason="text_selected")
        await eventually(lambda: self.manager._sessions[self.handle].closed.is_set())
        if self.bridge._flush_tasks:
            await asyncio.gather(*self.bridge._flush_tasks)
        calls_before_reopening = (len(self.model.requests), len(self.model.visual_requests))

        self.manager.config = replace(self.manager.config, voice_id="voice_test_friponne", voice_style="friponne")
        lease = await self.manager.arm("Goldaj", self.client, self.thread)
        await self.manager.subscribe("Goldaj", self.client, lease["lease_id"])
        await self.manager.create_session("Goldaj", self.client, self.thread, lease["lease_id"],
                                          "request_live_0002", SDP)
        self.assertEqual(len(self.provider.created), 2)
        payload = self.provider.created[-1]
        history = [part["text"] for item in payload["input"] if item["role"] == "assistant"
                   for part in item["content"]]
        self.assertTrue(any(stale in text for text in history), history)
        for config in self.provider.created:
            instructions = config["instructions"]
            self.assertIn("neutral (neutre)", instructions)
            self.assertEqual(instructions.count(intent_engine.INTENT_CATALOG_PROMPT), 1)
            self.assertNotIn(stale, instructions)
            self.assertNotIn("[INTENT:", instructions)
        entries = re.findall(r"\b([a-z]+) \(([^()]+)\)", intent_engine.INTENT_CATALOG_PROMPT)
        self.assertCountEqual(entries, intent_engine.INTENT_DISPLAY_NAMES.items())
        self.assertEqual(dict(entries)["playful"], "enjouée")
        self.assertTrue({"technical", "happy"}.isdisjoint(dict(entries)))
        self.assertIn(FRIPONNE_PACE_PROMPT, payload["instructions"])
        self.assertEqual(payload["audio"]["output"]["voice"], {"id": "voice_test_friponne"})
        self.assertEqual((len(self.model.requests), len(self.model.visual_requests)), calls_before_reopening)

    async def test_old_session_projection_cannot_reach_new_thread(self):
        context = self.manager._context(self.manager._sessions[self.handle])
        await self.manager.close("Goldaj", self.client, self.lease, reason="new_thread")
        await eventually(lambda: self.manager._sessions[self.handle].closed.is_set())
        new = await self.manager.arm("Goldaj", self.client, "thread_live_0002")
        _token, new_queue = await self.manager.subscribe("Goldaj", self.client, new["lease_id"])
        await self.manager.publish(context, {"type": "live_delegation", "intent": "excited", "attachments": []})
        await self.manager.publish(context, {"type": "live_transcript", "segments": []})
        self.assertTrue(new_queue.empty())
        with self.assertRaises(LiveSessionError):
            await self.manager.observe_playback("Goldaj", self.client, new["lease_id"],
                {"session_id": self.handle, "state": "drained"})


class LiveRuntimeFallbackTests(unittest.IsolatedAsyncioTestCase):
    async def test_optional_live_sqlite_failures_preserve_classic_runtime(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model = Model()
            delivered = []

            async def on_reply(reply):
                delivered.append(reply)

            runtime = Runtime(Dialogue(model, "Tu es Jade."), on_reply)
            await runtime.start()
            try:
                failures = (("LiveUsageLedger", sqlite3.OperationalError),
                            ("LiveUsageLedger", ValueError),
                            ("LiveSessionManager", sqlite3.OperationalError),
                            ("LiveConversationBridge", sqlite3.OperationalError))
                for index, (component, error_type) in enumerate(failures):
                    with self.subTest(component=component, failure=error_type.__name__):
                        config = LiveConfig(usage_db_path=str(root / str(index) / "usage.sqlite3"),
                            session_db_path=str(root / str(index) / "sessions.sqlite3"))
                        provider = FakeProvider()
                        with patch("src.jade_runtime.live_runtime." + component,
                                   side_effect=error_type("simulated unavailable or refused storage")):
                            manager = await create_mobile_live(runtime,
                                SimpleNamespace(live=config, api_key="offline-test-key"), provider=provider)
                        try:
                            if manager is not None:
                                caps = await manager.capabilities("Goldaj")
                                if component == "LiveUsageLedger":
                                    self.assertTrue(caps["available"])
                                    self.assertFalse(caps["usage"]["available"])
                                    self.assertFalse(manager._storage_failed)
                                    lease = await manager.arm("Goldaj", "client_no_usage", "thread_no_usage")
                                    await manager.subscribe("Goldaj", "client_no_usage", lease["lease_id"])
                                    opened = await manager.create_session("Goldaj", "client_no_usage", "thread_no_usage",
                                        lease["lease_id"], "request_no_usage", SDP)
                                    self.assertIn(opened["session_id"], manager._sessions)
                                    await manager.close("Goldaj", "client_no_usage", lease["lease_id"])
                                    self.assertTrue(manager._sessions[opened["session_id"]].closed.is_set())
                                else:
                                    self.assertFalse(caps["available"])
                            result = asyncio.get_running_loop().create_future()
                            await runtime.submit(Incoming("mobile", "Goldaj", "Toujours disponible ?",
                                channel="classic-fallback", message_id="fallback-" + str(index), force_reply=True),
                                result=result)
                            await result
                            await runtime.idle()
                            self.assertEqual(len(delivered), index + 1)
                            self.assertEqual(len(provider.created), 1 if component == "LiveUsageLedger" else 0)
                        finally:
                            if manager is not None:
                                await manager.stop()
                                if manager.bridge is not None:
                                    await manager.bridge.close()
            finally:
                await runtime.stop(graceful=False, timeout=1)


if __name__ == "__main__":
    unittest.main()
