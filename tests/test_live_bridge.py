"""Live continuity and effects, using real local business stores and fake models.

No OpenAI connection, audio device, Discord account or paid call is used.
"""
import asyncio
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest

from src.jade_runtime.cognitive_identity import volatile_identity
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.discord_live_provider import build_discord_live_config
from src.jade_runtime.documents import DocumentService
from src.jade_runtime.intent_engine import INTENTS, voice_direction
from src.jade_runtime.live_bridge import LiveConversationBridge, LiveJournalConflict
from src.jade_runtime.live_config import DECISION_QUESTION, LiveConfig
from src.jade_runtime.live_provider import LiveProviderError, _session_config
from src.jade_runtime.live_voice import FRIPONNE_PACE_PROMPT
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.orchestrator import Runtime
from src.jade_runtime.reminders import ReminderService
from src.jade_runtime.responses_chat import ResponsesChat
from src.jade_runtime.runtime_actions import Capability, RuntimeActions
from src.jade_runtime.trading_status import TradingReport
from src.jade_runtime.turn_metrics import record_model_usage
from src.jade_runtime.web_search import SearchHit, SearchJournal, SearchResponse, WebSearchService


OWNER = ("microphone", "goldaj")


class Model:
    def __init__(self):
        self.requests = []
        self.answer = "[INTENT:curious] Je garde le fil de notre conversation."

    async def complete(self, messages):
        self.requests.append(messages)
        record_model_usage(73, 19)
        return self.answer


class ToolModel(Model):
    def __init__(self, script):
        super().__init__()
        self.script = script

    async def complete_with_tools(self, messages, action):
        self.requests.append(messages)
        record_model_usage(120, 30)
        return await self.script(action)


class LiveBridgeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.store = MemoryStore(self.root / "memory.sqlite3")
        self.store.enable(OWNER)
        self.model = Model()
        self.memory = MemoryService(self.store, self.model)
        self.classic = []
        self.published = []
        self.sent = []
        self.reservations = []
        self.settlements = []
        self.allowed = True
        self.valid = True
        self.release_events = []
        self.deferred_writers = []

        async def on_reply(reply):
            self.classic.append(reply)

        async def publish(context, event):
            self.published.append(event)

        async def reserve(context, delegation):
            self.reservations.append(delegation)
            return "reserve-" + delegation if self.allowed else None

        async def settle(context, delegation, reservation, usage, status):
            self.settlements.append((delegation, reservation, usage, status))

        self.runtime = Runtime(Dialogue(self.model, "Tu es Jade, avec ta personnalité approuvée."),
                               on_reply, memory_service=self.memory)
        await self.runtime.start()
        self.bridge = LiveConversationBridge(self.runtime,
            journal_path=self.root / "live.sqlite3", publish=publish,
            reserve_delegation=reserve, settle_delegation=settle,
            fragment_wait_seconds=0, close_timeout=.1)
        self.ctx = {"owner": "Goldaj", "thread_id": "thread_live_01",
                    "session_id": "live_session_1", "generation": 1,
                    "valid": lambda: self.valid}
        await self.bridge.open_session(self.ctx)
        self.sequence = 0

    async def asyncTearDown(self):
        # Failed assertions must not leave a fake backend or writer holding
        # a SQLite file while TemporaryDirectory removes it on Windows.
        for event in self.release_events:
            event.set()
        await self.bridge.close()
        await self.runtime.stop(graceful=False, timeout=1)
        await self.finish_tasks()
        await self.finish_flushes()
        for writer in self.deferred_writers:
            await writer.close()
        await self.memory.close()
        self.temp.cleanup()

    async def send(self, event):
        self.sent.append(event)

    async def transcript(self, role, text, start=0, end=1000, *, eid=None, context=None):
        self.sequence += 1
        event = {"type": "session." + ("input" if role == "user" else "output")
                        + "_transcript.delta",
                 "event_id": eid or "event-" + str(self.sequence), "delta": text,
                 "start_ms": start, "end_ms": end}
        await self.bridge.handle_event(event, context or self.ctx, self.send)
        return event

    async def delegation(self, ident="delegation1", offset=1000, *, wait=True, context=None):
        self.sequence += 1
        event = {"type": "session.delegation.created", "event_id": "delegation-event-" + str(self.sequence),
                 "offset_ms": offset, "delegation": {"id": ident, "type": "delegation", "target": "client"}}
        await self.bridge.handle_event(event, context or self.ctx, self.send)
        if wait:
            await self.finish_tasks()
        return event

    async def finish_tasks(self):
        # These are business/persistence assertions, not a 3-second latency
        # contract. A slow Windows filesystem must not cancel an already
        # completed action while its journal commits. Keep the real delegation
        # deadline plus bounded persistence headroom, without injecting cancel.
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.bridge.delegation_timeout + 15
        for _ in range(6):
            tasks = [task for state in self.bridge.sessions.values() for task in state.tasks.values()]
            if not tasks:
                return
            _, pending = await asyncio.wait(tasks, timeout=max(0, deadline - loop.time()))
            if pending:
                self.fail("Live tasks exceeded delegation and persistence deadline")
            await asyncio.gather(*tasks, return_exceptions=True)
        self.fail("Live tasks did not finish")

    async def finish_flushes(self):
        # close_session deliberately bounds its wait, not the lifetime of
        # offline persistence. Join the actual work before inspecting storage.
        tasks = {state.flush_task for state in self.bridge.sessions.values()
                 if state.flush_task is not None}
        tasks.update(self.bridge._flush_tasks)
        if tasks:
            await asyncio.wait_for(asyncio.gather(*tasks), 10)

    async def close_and_flush(self, reason):
        await self.bridge.close_session(self.ctx, reason)
        await self.finish_flushes()

    def journal_rows(self, table):
        with closing(sqlite3.connect(self.root / "live.sqlite3")) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute("SELECT * FROM " + table)]

    def use_model(self, model):
        self.model = model
        self.runtime.dialogue.backend = model
        self.runtime.arbiter.backend = model

    async def test_live_context_measurements_and_channel_resumption_stay_local(self):
        async def resume(incoming):
            return "Suite du salon intercanal."

        self.runtime.cross_channel = SimpleNamespace(context_for=resume)
        seeded = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        self.assertIn("Suite du salon intercanal.", str(seeded["input"]))
        self.assertNotIn("Suite du salon intercanal.", seeded["instructions"])
        self.assertNotIn(seeded.context_key, json.dumps(seeded))
        self.bridge.context_usage(seeded.context_key, {"seconds": 20, "active_seconds": 18, "paused_seconds": 2})
        turn = self.runtime.dialogue.context_journal.view(key=seeded.context_key)["turn"]
        self.assertEqual(turn["native"]["seconds"], 20)
        self.assertGreater(turn["cost_usd"], 0)
        self.assertLessEqual(turn["native"]["instructions_bytes"], 16384)
        self.assertLessEqual(turn["native"]["input_bytes"], 7900)

    async def test_live_counters_separate_duplicates_from_delegated_calls(self):
        seeded = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        state = next(iter(self.bridge.sessions.values()))
        state.context["context_key"] = seeded.context_key
        await self.transcript("user", "Dis-moi ce que tu fais.")
        await self.delegation("first")
        await self.delegation("first")
        await self.delegation("replayed")
        turn = self.runtime.dialogue.context_journal.view(key=seeded.context_key)["turn"]
        self.assertEqual(turn["events"]["delegation_dialogue"], 1)
        self.assertEqual(turn["events"]["duplicate_delegation"], 2)
        self.assertEqual(len(self.model.requests), 1)

    async def test_real_input_pauses_an_occupation_in_live_and_classic(self):
        now = 1000
        actions = self.runtime.runtime_actions = RuntimeActions(clock=lambda: now)
        await actions.room.report({"room": "bedroom"})
        now += 90
        self.assertEqual(actions.home.state()["status"], "active")
        await self.transcript("user", "Tu faisais quoi ?")
        self.assertEqual(actions.home.state()["recent"]["kind"], "reading")
        self.assertIn("interrompue", actions.note().catalog())
        now += 80
        self.assertEqual(actions.home.state()["status"], "active")
        item = await self.runtime.submit(Incoming("discord", "Alice", "Jade ?"))
        self.assertEqual(actions.home.state()["status"], "paused")
        await item.finished

    async def test_native_transcript_replay_and_classic_live_context_round_trip(self):
        self.store.enable(("discord", "123"))
        self.store.put(("discord", "123"), kind="ordinary", scope="discord:100",
                       summary="Alice prépare un roman de fantasy.", significance="Projet d'Alice.")
        self.store.put_self_core(OWNER, summary="Jade a rencontré Alice pendant un atelier.",
                                 significance="Un épisode choisi par Jade.")
        seeded = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        self.assertIn("personnalité approuvée", seeded["instructions"])
        self.assertNotIn("[INTENT:", seeded["instructions"])
        self.assertIn("Alice", str(seeded["input"]))
        user_event = await self.transcript("user", "Notre héroïne s'appelle Hana.")
        await self.bridge.handle_event(user_event, self.ctx, self.send)
        await self.transcript("assistant", "Elle découvre une forêt.", 1200, 1800)
        self.assertEqual(self.model.requests, [])
        await self.close_and_flush("off")
        await self.bridge.close_session(self.ctx, "off")
        history = self.store.recent_conversation_turns(OWNER, "person")
        self.assertEqual(len(history), 2)
        self.assertIn("Hana", history[0]["content"])
        self.assertIn("interrompue", history[1]["content"])
        message = Incoming("mobile", "Goldaj", "Que fait Hana ensuite ?",
                           channel=self.ctx["thread_id"], message_id="written-1", force_reply=True)
        result = asyncio.get_running_loop().create_future()
        await self.runtime.submit(message, result=result)
        await result
        await self.runtime.idle()
        self.assertIn("Hana", str(self.model.requests[0]))
        again = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        self.assertIn("Que fait Hana ensuite", str(again["input"]))
        self.assertEqual(len(self.classic), 1)
        self.assertEqual(len(self.journal_rows("live_events")), 2)

    async def test_native_replies_project_one_intent_from_the_spoken_prefix(self):
        def intents():
            return [event["intent"] for event in self.published if event["type"] == "live_intent"]

        await self.transcript("user", "J'ai réussi mon examen.", 0, 500)
        await self.transcript("assistant", "Trop", 700, 800)
        self.assertEqual(intents(), [])
        event = await self.transcript("assistant", " bien ! Félicitations.", 800, 1400)
        await self.bridge.handle_event(event, self.ctx, self.send)
        await self.transcript("assistant", " Tu peux être fière.", 1410, 1630)
        self.assertEqual(intents(), ["excited"])
        await self.transcript("user", "Tu veux en savoir plus ?", 1800, 2100)
        await self.transcript("assistant", "Raconte-moi comment ça s'est passé.", 2200, 2750)
        await self.transcript("assistant", "Ah, pardon, ", 650, 690)
        self.assertEqual(intents(), ["excited", "curious"])
        self.assertEqual(self.model.requests, [])
        self.assertTrue(all("intent_hint" not in segment for segment in self.published[-1]["segments"]))

    async def test_delegated_intent_wins_over_native_transcript_for_its_reply(self):
        with self.assertLogs("jade.audit", level="INFO") as captured:
            await self.transcript("user", "Vérifie et explique-moi.", 0, 1000)
            await self.delegation()
            await self.transcript("assistant", "C'est génial, j'ai trouvé quelque chose !", 1200, 1800)
            await self.transcript("user", "Et pour l'autre ?", 2000, 2500)
            await self.transcript("assistant", "Pas de panique, on peut regarder.", 2800, 3500)
        records = [json.loads(record.getMessage()) for record in captured.records]
        selected = [item for item in records if item["event"] == "live_intent_selected"]
        self.assertEqual([(item["intent_tag"], item["intent_origin"]) for item in selected],
                         [("[INTENT:curious]", "delegated_reply"),
                          ("[INTENT:reassuring]", "native_classifier")])
        self.assertEqual([event["intent"] for event in self.published if event["type"] == "live_delegation"],
                         ["curious"])
        self.assertEqual([event["intent"] for event in self.published if event["type"] == "live_intent"],
                         ["reassuring"])

    async def test_mobile_delegation_follows_ack_with_dialogue_models_own_intent(self):
        classified = []
        async def choose(messages):
            classified.append(messages[-1]["text"])
            return {"intent":"curious", "variant":"B"}

        await self.close_and_flush("off")
        self.ctx.update(session_id="live_session_delegated", generation=2)
        self.bridge.select_expression = choose
        self.bridge.legacy_intent_estimation = False
        await self.bridge.open_session(self.ctx)
        with self.assertLogs("jade.audit", level="INFO") as captured:
            await self.transcript("user", "Vérifie ça.", 100, 500)
            await self.transcript("assistant", "Une seconde.", 690, 1050)
            active = next(s for s in self.bridge.sessions.values() if s.context["generation"] == 2)
            await active.visual.task
            self.model.answer = "[INTENT:angry] C’est inacceptable."
            await self.delegation("result", 500)
            await self.transcript("assistant", " C’est", 1300, 1440)
            await self.transcript("assistant", " inacceptable.", 1440, 1800)
        audit = [json.loads(record.getMessage()) for record in captured.records]
        selected = [record for record in audit if record["event"] == "live_intent_selected"]
        self.assertEqual([(r["intent"], r["intent_origin"]) for r in selected],
                         [("curious", "mobile_llm"), ("angry", "delegated_reply")])
        self.assertEqual((selected[0]["turn_id"], selected[0]["variant"]), ("face-1", "B"))
        self.assertEqual((selected[1]["turn_id"], selected[1]["delegation_id"]), ("face-2", "result"))
        cues = [e for e in self.published if e["type"] == "live_intent"]
        self.assertEqual([(r["turn_id"], r["intent"]) for r in selected],
                         [(e["turn_id"], e["intent"]) for e in cues])
        self.assertEqual([(e["turn_id"], e["intent"]) for e in cues], [("face-1","curious"), ("face-2","angry")])
        self.assertEqual(cues[-1]["continues_turn_id"], "face-1")
        self.assertEqual(classified, ["Une seconde."])
        self.assertTrue(any(voice_direction("angry") in e.get("content", "") for e in self.sent))

    async def test_mobile_stale_delegation_cannot_log_or_project_an_expression(self):
        entered, release = asyncio.Event(), asyncio.Event()
        self.release_events.append(release)

        class Delayed(Model):
            async def complete(self, messages):
                entered.set()
                await release.wait()
                return "[INTENT:angry] Voici le premier résultat."

        async def choose(messages):
            return {"intent":"curious", "variant":None}

        await self.close_and_flush("off")
        self.ctx.update(session_id="live_session_interrupted", generation=2)
        self.bridge.select_expression = choose
        self.bridge.legacy_intent_estimation = False
        self.use_model(Delayed())
        await self.bridge.open_session(self.ctx)
        active = next(s for s in self.bridge.sessions.values() if s.context["generation"] == 2)
        with self.assertLogs("jade.audit", level="INFO") as captured:
            await self.transcript("user", "Vérifie ça.", 100, 500)
            await self.transcript("assistant", "Une seconde.", 690, 1050)
            await active.visual.task
            await self.delegation("old_result", 500, wait=False)
            await asyncio.wait_for(entered.wait(), 5)
            await self.transcript("user", "Parlons plutôt d'autre chose.", 1500, 1700)
            await self.transcript("assistant", "Je t'écoute.", 1800, 2100)
            await active.visual.task
            release.set()
            await self.finish_tasks()
        self.assertTrue(any(e.get("delegation_id") == "old_result" and e.get("status") == "completed"
                            for e in self.published))
        audit = [json.loads(record.getMessage()) for record in captured.records]
        selected = [(r["turn_id"], r["intent"]) for r in audit if r["event"] == "live_intent_selected"]
        projected = [(e["turn_id"], e["intent"]) for e in self.published if e["type"] == "live_intent"]
        self.assertEqual(selected, [("face-1", "curious"), ("face-2", "curious")])
        self.assertEqual(projected, selected)

    async def test_mobile_failed_selector_logs_unavailable_without_an_invented_intent(self):
        async def unavailable(_context):
            raise TimeoutError()

        await self.close_and_flush("off")
        self.ctx.update(session_id="live_session_unavailable", generation=2)
        self.bridge.select_expression = unavailable
        self.bridge.legacy_intent_estimation = False
        await self.bridge.open_session(self.ctx)
        with self.assertLogs("jade.audit", level="INFO") as captured:
            await self.transcript("assistant", "Trop bien !", 100, 600)
            active = next(s for s in self.bridge.sessions.values() if s.context["generation"] == 2)
            await active.visual.task
        audit = [json.loads(record.getMessage()) for record in captured.records]
        outcomes = [r for r in audit if r["event"].startswith("live_intent_")]
        self.assertEqual([(r["event"], r["turn_id"]) for r in outcomes],
                         [("live_intent_unavailable", "face-1")])
        self.assertNotIn("intent", outcomes[0])
        self.assertNotIn("intent_tag", outcomes[0])
        self.assertEqual([e["type"] for e in self.published if e["type"] in
                          {"intent_unavailable", "live_intent"}], ["intent_unavailable"])

    async def test_mobile_decisions_project_intent_from_trusted_sideband_before_assistant_text(self):
        requests = []

        async def choose(messages):
            requests.append(messages)
            return {"intent": "neutral", "variant": None}

        await self.close_and_flush("off")
        self.ctx.update(session_id="live_session_decisions", generation=2, expression_decisions=True)
        self.bridge.select_expression = choose
        self.bridge.legacy_intent_estimation = False
        await self.bridge.open_session(self.ctx)
        source = await self.transcript("user", "Tu ne devineras jamais ce qui s'est passé.", 100, 500)
        decision = {
            "type": "decision.event", "event_id": "decision-1",
            "delegation_id": None, "trigger_id": "trigger-1",
            "source_event_type": source["type"], "source_event_id": source["event_id"],
            "event": {"type": "decision.completed", "decision": {"answers": [
                {"type": "choice", "name": DECISION_QUESTION, "choice": "surprised"},
            ]}},
        }
        with self.assertLogs("jade.audit", level="INFO") as captured:
            await self.bridge.handle_event(decision, self.ctx, self.send)
        audit = json.loads(captured.records[0].getMessage())
        self.assertEqual(audit["intent_origin"], "live_decisions_input")
        self.assertEqual(self.published[-1]["type"], "live_intent")
        self.assertEqual(self.published[-1]["intent"], "surprised")
        self.assertNotIn("variant", self.published[-1])
        self.assertNotIn("source_event_id", self.published[-1])
        await self.bridge.handle_event(decision, self.ctx, self.send)
        await self.transcript("assistant", "Ah bon ?", 680, 800)
        self.assertEqual(len([e for e in self.published if e["type"] == "live_intent"]), 1)
        self.assertEqual(requests, [])
        self.assertEqual(self.sent, [])

    async def test_new_native_intents_wait_for_fragments_and_keep_comfort_distinct(self):
        def intentions():
            return [event["intent"] for event in self.published if event["type"] == "live_intent"]

        await self.transcript("user", "Que ressens-tu face à cette injustice ?", 0, 500)
        await self.transcript("assistant", "Je suis en col", 700, 800)
        self.assertEqual(intentions(), [])
        completed = await self.transcript("assistant", "ère face à cette injustice.", 800, 1300)
        await self.bridge.handle_event(completed, self.ctx, self.send)
        await self.transcript("assistant", " Je veux qu'on le dise clairement.", 1300, 1700)
        self.assertEqual(intentions(), ["angry"])

        await self.transcript("user", "Je suis triste.", 2000, 2300)
        await self.transcript("assistant", "Prends ton temps, je suis là.", 2500, 3000)
        self.assertEqual(intentions(), ["angry", "reassuring"])

        await self.transcript("user", "Et toi, pour la fin de cette histoire ?", 3300, 3800)
        await self.transcript("assistant", "Je suis tr", 4000, 4200)
        self.assertEqual(intentions(), ["angry", "reassuring"])
        await self.transcript("assistant", "iste de la voir se terminer.", 4200, 4700)
        self.assertEqual(intentions(), ["angry", "reassuring", "sad"])
        self.assertEqual(self.model.requests, [])

    async def test_every_delegated_intent_wins_and_its_voice_cue_stays_silent(self):
        labels = ("sad", "neutral", "angry", "playful", "excited", "curious",
                  "tender", "reassuring", "serious", "surprised")
        self.assertEqual(set(labels), INTENTS)
        for index, label in enumerate(labels):
            with self.subTest(intent=label):
                offset = index * 3000
                ident = f"intent_{label}"
                spoken = f"Voici le résultat numéro {index + 1}."
                self.model.answer = f"[INTENT:{label}] {spoken}"
                await self.transcript("user", f"Vérifie le résultat numéro {index + 1}.", offset, offset + 500)
                await self.delegation(ident, offset + 500)
                await self.transcript("assistant", "Génial, j'ai trouvé le résultat !", offset + 800, offset + 1500)
                delivered = [event for event in self.sent if event.get("delegation_id") == ident]
                directions = [event["content"] for event in delivered
                              if event["type"] == "session.thinking.append" and event["content"]]
                expected = [] if label == "neutral" else [f"Direction vocale pour ce résultat : {voice_direction(label)}"]
                self.assertEqual(directions, expected)
                self.assertEqual([event["content"] for event in delivered
                                  if event["type"] == "session.commentary.append"], [spoken])
                self.assertTrue(all("[INTENT" not in event.get("content", "") for event in delivered))
        self.assertEqual([event["intent"] for event in self.published if event["type"] == "live_delegation"],
                         list(labels))
        self.assertFalse(any(event["type"] == "live_intent" for event in self.published))
        self.assertEqual(self.classic, [])

    async def test_live_mood_uses_audible_output_once_without_claiming_a_drained_transcript(self):
        key = ("mobile", self.ctx["thread_id"])
        mood = self.runtime.dialogue.mood
        await self.transcript("user", "Une surprise ?", 0, 250)
        await self.transcript("assistant", "[INTENT:playful] Une petite !", 300, 600)
        self.assertIsNone(mood.current(key))
        await self.bridge.observe_playback(self.ctx, {"state": "playing"})
        strength = mood.current(key).strength
        await self.bridge.observe_playback(self.ctx, {"state": "playing"})
        self.assertLessEqual(mood.current(key).strength, strength)
        self.assertEqual(self.published[-1]["segments"][-1]["playback"], "unknown")
        continuation = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        self.assertIn("Humeur récente de Jade", continuation["instructions"])
        other = await self.bridge.prepare_context("Goldaj", "other_live_01")
        self.assertNotIn("Humeur récente de Jade", other["instructions"])
        await self.transcript("user", "Tu es toujours là ?", 700, 1100)
        await self.transcript("assistant", "[INTENT:serious] Oui.", 1300, 1600)
        self.assertEqual(mood.current(key).intent, "playful")
        await self.bridge.observe_playback(self.ctx, {"state": "playing"})
        self.assertEqual(mood.current(key).intent, "serious")
        await self.close_and_flush("offline")
        row = self.store.thread_turns(OWNER, limit=1)[0]
        self.assertIn("Humeur récente", mood.for_reference(
            ("mobile", OWNER[1], row["source_message_id"])))

    async def test_friponne_keeps_rapid_delivery_across_delegated_moods(self):
        self.bridge.voice_style = "friponne"
        for index, intent in enumerate(("sad", "surprised", "neutral")):
            with self.subTest(intent=intent):
                offset = index * 3000
                ident = f"friponne_{intent}"
                spoken = f"Voici le résultat numéro {index + 1}."
                self.model.answer = f"[INTENT:{intent}] {spoken}"
                await self.transcript("user", f"Vérifie le résultat numéro {index + 1}.", offset, offset + 500)
                await self.delegation(ident, offset + 500)
                await self.transcript("assistant", spoken, offset + 800, offset + 1500)
                delivered = [event for event in self.sent if event.get("delegation_id") == ident]
                directions = [event["content"] for event in delivered
                              if event["type"] == "session.thinking.append" and event["content"]]
                self.assertEqual(len(directions), 1)
                self.assertIn(FRIPONNE_PACE_PROMPT, directions[0])
                self.assertNotIn("slower", directions[0])
                self.assertEqual([event["content"] for event in delivered
                                  if event["type"] == "session.commentary.append"], [spoken])
        self.assertEqual([event["intent"] for event in self.published if event["type"] == "live_delegation"],
                         ["sad", "surprised", "neutral"])

    async def test_native_opening_moods_do_not_depend_on_transcript_chunking(self):
        cases = (
            ("sad", "Je suis triste.", " Je me demande comment ça a pu arriver."),
            ("angry", "Je suis en colère.", " C’est important de le dire."),
            ("sad", "Oh ! Je suis triste.", " Raconte-moi ce qui s'est passé."),
        )
        offset = 0
        for label, opening, continuation in cases:
            for fragmented in (False, True):
                with self.subTest(intent=label, fragmented=fragmented, opening=opening):
                    count = sum(event["type"] == "live_intent" for event in self.published)
                    await self.transcript("user", "Et toi, que ressens-tu ?", offset, offset + 500)
                    pieces = (opening, continuation) if fragmented else (opening + continuation,)
                    for index, piece in enumerate(pieces):
                        await self.transcript("assistant", piece, offset + 700 + index * 500, offset + 1200 + index * 500)
                    intents = [event["intent"] for event in self.published if event["type"] == "live_intent"]
                    self.assertEqual(intents[count:], [label])
                    offset += 3000

    async def test_standalone_interjection_waits_for_sad_or_angry_continuation(self):
        for index, (label, continuation) in enumerate((
            ("sad", " Je suis triste."), ("angry", " Je suis en colère."),
        )):
            with self.subTest(intent=label):
                offset = index * 3000
                count = sum(event["type"] == "live_intent" for event in self.published)
                await self.transcript("user", "Que ressens-tu ?", offset, offset + 500)
                await self.transcript("assistant", "Oh !", offset + 700, offset + 900)
                self.assertEqual(sum(event["type"] == "live_intent" for event in self.published), count)
                await self.transcript("assistant", continuation, offset + 900, offset + 1600)
                intents = [event["intent"] for event in self.published if event["type"] == "live_intent"]
                self.assertEqual(intents[count:], [label])

    async def test_interjection_only_closes_without_starting_a_late_emotional_reaction(self):
        await self.transcript("user", "Tu as vu ?", 0, 500)
        await self.transcript("assistant", "Oh !", 700, 1000)
        await self.bridge.observe_playback(self.ctx, {"state": "drained", "offset_ms": 1000})
        await self.close_and_flush("idle")
        self.assertTrue(all(state.closed for state in self.bridge.sessions.values()))
        # No selected mood overrides the avatar's normal finish/close reset to
        # neutral. A final transcript is preserved without a new animation.
        self.assertFalse(any(event["type"] == "live_intent" for event in self.published))
        projection = [event for event in self.published if event["type"] == "live_transcript"][-1]
        self.assertEqual(projection["segments"][-1]["text"], "Oh !")
        self.assertEqual(projection["segments"][-1]["status"], "complete")
        self.assertEqual(self.model.requests, [])

    async def test_late_cache_invalidation_loads_inside_dialogue_lock(self):
        await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        incoming = Incoming("mobile", "Goldaj", "Continue.", channel=self.ctx["thread_id"], force_reply=True)
        prepared = await self.runtime.prepare_turn(incoming)
        await self.transcript("user", "Le nom du royaume est Tsuki.")
        await self.transcript("assistant", "Je garde ce nom en tête.", 1100, 1500)
        await self.close_and_flush("idle")
        await self.runtime.dialogue.respond(incoming, **prepared.dialogue_arguments())
        self.assertIn("Tsuki", str(self.model.requests[-1]))

    async def test_live_progress_and_selected_intent_visible_without_closing_session(self):
        with self.assertLogs("jade.audit", level="INFO") as captured:
            await self.transcript("user", "Bonjour Jade !", 0, 100)
            await self.transcript("assistant", "Trop ", 300, 400)
            event = await self.transcript("assistant", "bien !", 400, 500)
            await self.bridge.handle_event(event, self.ctx, self.send)
        records = [json.loads(record.getMessage()) for record in captured.records]
        progress = [item for item in records if item["event"] == "live_transcript_delta"]
        self.assertEqual([item["input_text"] for item in progress if item["role"] == "user"],
                         ["Bonjour Jade !"])
        self.assertEqual("".join(item["raw_output"] for item in progress
                                 if item["role"] == "assistant"), "Trop bien !")
        intents = [item for item in records if item["event"] == "live_intent_selected"]
        self.assertEqual(len(intents), 1)
        self.assertEqual(intents[0]["intent_tag"], "[INTENT:excited]")
        self.assertEqual(intents[0]["intent_origin"], "native_classifier")
        self.assertEqual(intents[0]["source_platform"], "mobile")
        self.assertEqual(intents[0]["live_session"], progress[0]["live_session"])
        self.assertFalse(any(item.get("phase") == "session_closed" for item in records))
        self.assertEqual(self.model.requests, [])

    async def test_live_progress_does_not_log_a_split_credential(self):
        with self.assertLogs("jade.audit", level="INFO") as captured:
            await self.transcript("user", "Voici sk-abc", 0, 100)
            await self.transcript("user", "defghijklmnopqrstuvwxyz ", 100, 200)
            await self.transcript("assistant", "Merci.", 300, 400)
        records = [json.loads(record.getMessage()) for record in captured.records]
        lines = [item.get("input_text", "") for item in records
                 if item["event"] in ("live_transcript_delta", "live_transcript_raw")]
        self.assertIn("Voici ", lines)
        self.assertNotIn("sk-abc", "".join(lines))
        self.assertNotIn("defghijklmnopqrstuvwxyz", "".join(lines))

    async def test_live_raw_trace_reassembles_and_deduplicates_before_intent_cleanup(self):
        with self.assertLogs("jade.audit", level="INFO") as captured:
            first = await self.transcript("user", "Bonjour ", 0, 100)
            await self.bridge.handle_event(first, self.ctx, self.send)
            await self.transcript("user", "Jade !", 100, 200)
            await self.transcript("assistant", "[INTENT:play", 300, 400)
            await self.transcript("assistant", "ful] Salut !", 400, 500)
            await self.close_and_flush("off")
        raw = [json.loads(record.getMessage()) for record in captured.records]
        intents = [item for item in raw if item.get("event") == "live_intent_selected"]
        self.assertEqual([item["intent_tag"] for item in intents], ["[INTENT:playful]"])
        self.assertEqual(intents[0]["intent_origin"], "native_tag")
        raw = [item for item in raw if item.get("event") == "live_transcript_raw"]
        self.assertEqual([item["input_text"] for item in raw
                          if item["phase"] == "role_change"], ["Bonjour Jade !"])
        final = [item for item in raw if item["phase"] == "session_closed"]
        self.assertEqual(final[0]["input_text"], "Bonjour Jade !")
        self.assertEqual(final[1]["raw_output"], "[INTENT:playful] Salut !")

    async def test_no_persistent_transcript_without_memory(self):
        await self.close_and_flush("off")
        self.runtime.memory_service = None
        self.ctx = dict(self.ctx, session_id="no_memory", generation=2)
        await self.bridge.open_session(self.ctx)
        with self.assertLogs("jade.audit", level="INFO") as captured:
            # Marker makes the assertion independent of other diagnostic events.
            from src.jade_runtime.session_logging import event
            event("test_fixture")
            await self.transcript("user", "Une phrase volatile confidentielle.")
            await self.transcript("assistant", "Un retour volatile.", 1100, 1500)
            await self.close_and_flush("off")
        # Operator diagnostics and memory retention are deliberately separate.
        raw = [json.loads(item.getMessage()) for item in captured.records]
        final = [item for item in raw if item.get("event") == "live_transcript_raw"
                 and item.get("phase") == "session_closed"]
        self.assertEqual(final[0]["input_text"], "Une phrase volatile confidentielle.")
        self.assertEqual(final[1]["raw_output"], "Un retour volatile.")
        self.assertFalse(any(row["delta"] for row in self.journal_rows("live_events")))
        self.assertEqual(self.store.recent_conversation_turns(OWNER, "person"), [])
        volatile = self.runtime.dialogue.history[("mobile", self.ctx["thread_id"])]
        self.assertIn("volatile confidentielle", str(volatile))

    async def test_duplicate_payload_conflict_and_two_client_admission(self):
        event = await self.transcript("user", "Une seule demande.", eid="same")
        with self.assertRaises(LiveJournalConflict):
            await self.bridge.handle_event(dict(event, delta="Autre contenu."), self.ctx, self.send)
        await self.close_and_flush("off")
        candidates = [dict(self.ctx, session_id="new_" + str(i), generation=i + 2) for i in range(2)]
        results = await asyncio.gather(*(self.bridge.open_session(ctx) for ctx in candidates), return_exceptions=True)
        self.assertEqual(sum(isinstance(result, LiveJournalConflict) for result in results), 1)
        with self.assertRaises(LiveJournalConflict):
            await self.bridge.open_session(self.ctx)

    async def test_delegation_uses_existing_tools_once_without_second_delivery(self):
        self.runtime.document_service = DocumentService(self.root / "documents", memory_store=self.store,
                                                        access_mode="owner")
        self.runtime.reminder_service = ReminderService(self.root / "reminders.sqlite3")
        searches = []

        class Search:
            name = "fake"
            async def search(self, query, **kwargs):
                searches.append(query)
                return SearchResponse((SearchHit("Source", "https://example.test/source", "Un fait vérifié."),))

        self.runtime.web_service = WebSearchService(Search(), SearchJournal(self.root / "search.jsonl"))
        due = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()

        async def script(action):
            query = json.dumps({"query": "un fait actuel public", "reason": "Vérifier la demande."})
            await action.web_search(query, call_id="web1")
            await action.web_search(query, call_id="web1")
            doc = json.dumps({"filename": "notes.txt", "content": "Le résultat utile."})
            await action.create_document(doc)
            await action.create_document(doc)
            reminder = json.dumps({"action": "create", "title": "Relire le résultat", "due_at": due, "id": None})
            await action.manage_reminder(reminder)
            await action.manage_reminder(reminder)
            action.used = True
            await action(json.dumps({"kind": "core_relationship", "summary": "Jade a choisi de retenir ce projet.",
                                     "significance": "Décision libre de Jade."}))
            return "[INTENT:excited] Ton document et ton rappel sont prêts."

        self.use_model(ToolModel(script))
        await self.transcript("user", "Recherche ce fait, prépare les notes et un rappel.")
        await self.delegation()
        self.assertEqual(len(self.model.requests), 1)
        self.assertEqual(len(searches), 1)
        self.assertEqual(len(self.runtime.reminder_service.store.list()), 1)
        self.assertEqual(len(list((self.root / "documents").glob("*.bin"))), 1)
        self.assertEqual([row["kind"] for row in self.store.list_for_account(OWNER)], ["core_relationship"])
        self.assertEqual(self.classic, [])
        completed = [event for event in self.published if event["type"] == "live_delegation"][-1]
        self.assertEqual(completed["intent"], "excited")
        self.assertTrue(completed["attachments"][0]["url"].startswith("/api/documents/"))
        self.assertFalse(any("[INTENT" in event.get("content", "") for event in self.sent))
        self.assertEqual([event["type"] for event in self.sent], [
            "session.thinking.append", "session.thinking.append", "session.commentary.append",
        ])
        self.assertEqual({event["delegation_id"] for event in self.sent}, {"delegation1"})
        self.assertEqual(self.sent[0]["content"], "")
        self.assertIn(voice_direction("excited"), self.sent[1]["content"])
        self.assertEqual(self.sent[2]["content"], "Ton document et ton rappel sont prêts.")
        self.assertEqual(self.settlements[-1][2], {"input_tokens": 120, "output_tokens": 30})
        await self.delegation()  # New event ID, same delegation ID.
        await self.delegation("duplicate_id_for_same_input")
        self.assertEqual(len(self.model.requests), 1)

        async def reject_voice_direction(event):
            if event["type"] == "session.thinking.append" and event["content"]:
                raise LiveProviderError("test_voice_cue_rejected")
            self.sent.append(event)

        self.send = reject_voice_direction
        # A genuinely repeated user request has new input IDs and remains actionable.
        await self.transcript("user", "Recherche ce fait, prépare les notes et un rappel.", 6000, 7000)
        await self.delegation("second_request", 7000)
        self.assertEqual(len(self.model.requests), 2)
        self.assertEqual(self.sent[-1]["delegation_id"], "second_request")
        self.assertEqual(self.sent[-1]["type"], "session.commentary.append")
        self.assertEqual(self.sent[-1]["content"], "Ton document et ton rappel sont prêts.")
        self.assertEqual(self.settlements[-1][-1], "completed")
        self.assertEqual(len(self.runtime.reminder_service.store.list()), 2)

    async def test_hyperliquid_delegation_speaks_details_on_mobile_and_discord(self):
        amount = "47193.20"
        answer = f"Le PnL latent est de {amount} USD."
        report = TradingReport("12 min", {
            "assets": {"BTC": {"position": {"unrealized_pnl_usd": amount}}},
        })
        calls = []

        class Reader:
            async def read(self):
                calls.append(True)
                return report

        self.runtime.runtime_actions = RuntimeActions(self.store, trading_reader=Reader())

        async def script(action):
            result = await action.runtime_action(json.dumps({
                "operation": "trading_status", "target": "", "value": "", "offset": 0,
            }), call_id="trading")
            self.assertEqual(result["trading"]["assets"]["BTC"]["position"]["unrealized_pnl_usd"], amount)
            return "[INTENT:neutral] " + answer

        self.use_model(ToolModel(script))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        discord_context = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                               session_id="discord-native-session", generation=2, source=discord)
        for context in (self.ctx, discord_context):
            with self.subTest(owner=context["owner"]):
                seed = await self.bridge.prepare_context(
                    context["owner"], context["thread_id"], source=context.get("source"))
                self.assertIn("trading_status", seed["instructions"])
                await self.bridge.open_session(context)
                await self.transcript("user", "Quel est le PnL latent de BTC ?", context=context)
                delegation_id = "lookup-" + context["session_id"]
                await self.delegation(delegation_id, context=context)
                await self.delegation(delegation_id, context=context)
                spoken = [event["content"] for event in self.sent
                          if event["type"] == "session.commentary.append"
                          and event["delegation_id"] == delegation_id]
                self.assertEqual(spoken, [answer])
        self.assertEqual(calls, [True, True])

    async def test_web_reader_delegation_on_mobile_and_discord_without_tavily(self):
        from src.jade_runtime.web_reader.service import Reader
        from src.jade_runtime.web_reader.transport import Resource
        reads = []

        def fixture(url, **kwargs):
            reads.append(url)
            return Resource(url, b"<h1>Test</h1><p>Texte complet sur la page.</p>")

        reader = Reader(self.root / "pages.sqlite3", fetcher=fixture)
        self.addAsyncCleanup(reader.close)
        self.runtime.web_service = WebSearchService(None, SearchJournal(self.root / "search.jsonl"))
        self.runtime.web_service.reader = reader
        answer = "La page contient bien le paragraphe."

        async def script(action):
            self.assertIsNone(action.web_search)
            for _ in range(2):
                result = await action.web_reader(json.dumps({
                    "url": "https://example.test/guide", "mode": "actualiser",
                }), name="jade_web_open", call_id="lecture")
                self.assertIn("Texte complet", result["texte"])
            return "[INTENT:neutral] " + answer

        self.use_model(ToolModel(script))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        discord_context = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                               session_id="discord-native-session", generation=2, source=discord)
        for context in (self.ctx, discord_context):
            seed = await self.bridge.prepare_context(
                context["owner"], context["thread_id"], source=context.get("source"))
            self.assertIn("consultation d'un lien", seed["instructions"])
            await self.bridge.open_session(context)
            await self.transcript("user", "Lis le site", context=context)
            did = "web-" + context["session_id"]
            await self.delegation(did, context=context)
            await self.delegation(did, context=context)
            self.assertEqual([e["content"] for e in self.sent
                              if e["type"] == "session.commentary.append"
                              and e["delegation_id"] == did], [answer])
        self.assertEqual(len(reads), 2)
        self.assertEqual(self.classic, [])

    async def test_thread_decisions_attributed_in_mobile_and_discord_delegations(self):
        account = ("discord", "123")
        self.store.enable(account)
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        dc = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                  session_id="discord-native-session", generation=2, source=discord)
        for key, place, source, color in [(OWNER, "person", "mobile", "rouge"),
                                          (account, "discord:700", "discord_voice", "jaune")]:
            self.store.append_conversation_turn(key, place, source_platform=source, message_id=color,
                user_content=f"Alice ({source}): Pour la maquette Atlas, on garde le {color}.",
                assistant_content="Je propose du bois. La taille reste à trancher.")
        for context, color, other in ((self.ctx, "rouge", "jaune"), (dc, "jaune", "rouge")):
            await self.bridge.open_session(context)
            await self.transcript("user", "On en était où pour Atlas ?", context=context)
            await self.delegation("fil-" + context["session_id"], context=context)
            model_data = str(self.model.requests[-1][1:])
            self.assertIn("Décision explicite", model_data)
            self.assertIn("Jade · Proposition", model_data)
            self.assertIn("Question ouverte", model_data)
            self.assertIn(color, model_data)
            self.assertNotIn(other, model_data)
            self.assertNotIn("maquette Atlas", self.model.requests[-1][0]["content"])
        self.assertEqual(len(self.model.requests), 2)
        self.assertFalse(self.classic)

    async def test_live_delegation_finds_early_topic_before_the_session_is_saved(self):
        await self.transcript("user", "La couleur du phare Altaïr ?", start=0, end=500)
        await self.transcript("assistant", "Vermillon.", start=600, end=900)
        for n in range(1, 8):
            await self.transcript("user", f"Autre sujet {n}", start=n*1000, end=n*1000+500)
            await self.transcript("assistant", f"Un autre échange {n}", start=n*1000+600, end=n*1000+900)
        await self.transcript("user", "C'était quelle couleur pour Altaïr ?", start=8000, end=8900)
        await self.delegation("fil-avant-sauvegarde", offset=8900)
        self.assertIn("Vermillon", str(self.model.requests[-1][1:]))
        self.assertEqual(len(self.model.requests), 1)

    async def test_google_card_and_followup_on_mobile_and_discord_live(self):
        from unittest.mock import AsyncMock
        from src.jade_runtime.config import Settings
        from src.jade_runtime.web_reader.google import Google, _document
        from src.jade_runtime.web_reader.service import Reader

        reader = Reader(self.root / "pages.sqlite3")
        reader.google = Google(self.root)
        reader.google.read = AsyncMock(return_value=_document("conversion", {
            "values": ["Mile 1", "Kilomètre 1,60934"], "links": [],
            "blocks": ["Convertisseur de distance", "Détails. " * 800 + "Dernier renseignement"]}))
        backup = SimpleNamespace(name="backup", search=AsyncMock())
        self.runtime.web_service = WebSearchService(backup, SearchJournal(self.root / "search.jsonl"))
        self.runtime.web_service.reader = reader
        result = "Un mile vaut environ 1,61 kilomètre."

        async def create(**request):
            last = request["input"][-1]
            tools = {t["name"] for t in request["tools"]}
            if last.get("type") != "function_call_output":
                name = "jade_web_search"
                args = {"query": "un mile en kilomètres", "reason": "Conversion demandée"}
            elif last["call_id"] == "jade_web_search":
                content = json.loads(last["output"])
                self.assertEqual(content["provider"], "google")
                self.assertIn("1,60934", content["page"]["texte"])
                name = "jade_web_read"
                args = {"ref": content["page"]["ref"], "offset": content["page"]["next_offset"]}
            else:
                self.assertIn("Dernier renseignement", last["output"])
                return dict(status="completed", output_text="[INTENT:neutral] " + result, output=[])
            self.assertIn(name, tools)
            return dict(status="completed", output_text="", output=[
                dict(type="reasoning", encrypted_content="opaque-" * 1600),
                dict(type="function_call", name=name, call_id=name, arguments=json.dumps(args))])

        self.use_model(ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)), Settings()))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        dc = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                  session_id="discord-native-session", generation=2, source=discord)
        for context in (self.ctx, dc):
            await self.bridge.open_session(context)
            await self.transcript("user", "Vérifie sur Google combien fait un mile en kilomètres.",
                                  context=context)
            did = "google-" + context["session_id"]
            await self.delegation(did, context=context)
            self.assertEqual([e["content"] for e in self.sent
                              if e["type"] == "session.commentary.append"
                              and e["delegation_id"] == did], [result])
        self.assertEqual(reader.google.read.await_count, 2)
        backup.search.assert_not_awaited()
        self.assertEqual(self.classic, [])

    async def test_weather_delegation_uses_the_same_reader_for_mobile_and_discord(self):
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)
        answer = "Mon décor montre de la neige à l’aube. Open-Meteo signale un ciel couvert."
        queries = []

        async def read_weather(target):
            queries.append(target)
            return {"display": {"status": "rapporté", "phase": "dawn", "condition": "snow"},
                    "weather": {"status": "ready", "condition": "cloudy", "source": "open-meteo"}}

        actions.register_world_weather_reader(read_weather)

        async def script(action):
            result = await action.runtime_action(json.dumps({
                "operation": "weather_status", "target": "", "value": "", "offset": 0,
            }), call_id="weather")
            self.assertEqual(result["display"]["condition"], "snow")
            self.assertEqual(result["weather"]["condition"], "cloudy")
            return "[INTENT:neutral] " + answer

        self.use_model(ToolModel(script))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        discord_context = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                               session_id="discord-native-session", generation=2, source=discord)
        for context in (self.ctx, discord_context):
            with self.subTest(owner=context["owner"]):
                seed = await self.bridge.prepare_context(
                    context["owner"], context["thread_id"], source=context.get("source"))
                self.assertIn("weather_status", seed["instructions"])
                self.assertIn("de ta propre initiative", seed["instructions"])
                await self.bridge.open_session(context)
                await self.transcript("user", "Qu’est-ce qu’on voit par ta fenêtre ?", context=context)
                delegation_id = "weather-" + context["session_id"]
                await self.delegation(delegation_id, context=context)
                spoken = [event["content"] for event in self.sent
                          if event["type"] == "session.commentary.append"
                          and event["delegation_id"] == delegation_id]
                self.assertEqual(spoken, [answer])
        self.assertEqual(queries, ["", ""])

    async def test_live_delegation_follows_reported_game_without_broadcasting(self):
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)

        async def script(action):
            result = await action.runtime_action(json.dumps({
                "operation": "match_update", "target": "new", "offset": 0,
                "value": json.dumps({"title": "Quiz", "teams": ["A", "B"]})}), call_id="match")
            self.assertTrue(result["changed"])
            return "[INTENT:happy] On commence à zéro partout."

        self.use_model(ToolModel(script))
        await self.transcript("user", "Tiens le score du quiz entre A et B.")
        await self.delegation()
        self.assertEqual(self.settlements[-1][-1], "completed")
        board = await actions.for_turn(Incoming("discord", "Joueur", "Score ?"))(json.dumps({
            "operation": "match_read", "target": "", "offset": 0, "value": ""}))
        self.assertEqual(board["scores"], [0, 0])

    async def test_report_followup_between_mobile_and_discord_live(self):
        from src.jade_runtime.local_reports import LocalReports
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)
        actions.reports = LocalReports(self.runtime, actions)
        self.addAsyncCleanup(actions.reports.close)
        self.store.enable(("discord", "123"))
        self.assertTrue(self.store.complete_link(("discord", "123"), self.store.begin_link(OWNER)))
        saved = []

        async def script(action):
            body = {"operation": "report_read" if saved else "report_run", "offset": 0,
                    "value": "", "target": saved[0] if saved else "diagnostic"}
            result = await action.runtime_action(json.dumps(body), call_id="manual")
            if not saved:
                saved.append(result.get("id") or result["mission"]["id"])
                return "[INTENT:neutral] J’ai lancé le diagnostic local."
            self.assertEqual(result["mission"]["state"], "succeeded", result)
            self.assertEqual(result["mission"]["next_step"], 3)
            return "[INTENT:neutral] Les trois étapes du diagnostic ont abouti."

        self.use_model(ToolModel(script))
        await self.transcript("user", "Fais ton diagnostic et garde le résultat.")
        await self.delegation("report-mobile")
        self.assertEqual(self.settlements[-1][-1], "completed")
        self.assertTrue(saved)
        if saved[0] in actions.reports._jobs:
            await asyncio.wait_for(actions.reports._jobs[saved[0]], 5)
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        other = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                     session_id="discord-native-session", generation=2, source=discord)
        seed = await self.bridge.prepare_context(other["owner"], other["thread_id"], source=discord)
        self.assertIn("report_read", seed["instructions"])
        await self.bridge.open_session(other)
        await self.transcript("user", "Comment a fini ton diagnostic ?", context=other)
        await self.delegation("report-discord", context=other)
        self.assertEqual(self.settlements[-1][-1], "completed")

    async def test_link_from_either_live_transport_arrives_on_the_active_phone(self):
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)
        self.store.enable(("discord", "123"))
        self.assertTrue(self.store.complete_link(("discord", "123"), self.store.begin_link(OWNER)))
        thread = self.ctx["thread_id"]

        async def script(action):
            args = json.dumps({"operation": "device_request", "target": "route",
                               "value": "Place du Marché", "offset": 0})
            result = await action.runtime_action(args, call_id="link")
            self.assertEqual(result["status"], "proposé")
            return "[INTENT:neutral] Touche le lien dans le salon si tu veux l’itinéraire."

        self.use_model(ToolModel(script))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        other = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                     session_id="discord-native-session", generation=2, source=discord)
        for context in (self.ctx, other):
            seed = await self.bridge.prepare_context(context["owner"], context["thread_id"],
                                                     source=context.get("source"))
            self.assertIn("device_request", seed["instructions"])
            await self.bridge.open_session(context)
            await self.transcript("user", "Je vais place du Marché, prépare le trajet.", context=context)
            actions.phone.heartbeat(thread)
            await self.delegation("directions-" + context["session_id"], context=context)
            self.assertEqual(self.settlements[-1][-1], "completed")
            command = actions.devices.offer(thread)
            self.assertEqual(command["value"], "Place du Marché")
            self.assertTrue(actions.devices.report(thread, {"id": command["id"], "status": "dismissed"}))

    async def test_mobile_live_can_ask_for_one_position_without_confusing_weather_city(self):
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)
        thread = self.ctx["thread_id"]

        async def script(action):
            raw = json.dumps({"operation": "phone_position", "target": "", "offset": 0, "value": ""})
            pending = asyncio.create_task(action.runtime_action(raw, call_id="location"))
            async def mobile():
                while not (ticket := actions.phone.heartbeat(thread)):
                    if pending.done():
                        return
                    await asyncio.sleep(.005)
                actions.phone.report(thread, {"id": ticket["id"], "status": "denied"})
            await asyncio.wait_for(mobile(), 3)
            self.assertEqual(await pending, {"status": "denied"})
            return "[INTENT:neutral] Je n’ai pas la position du téléphone."

        self.use_model(ToolModel(script))
        await self.transcript("user", "Où est mon téléphone maintenant ?")
        await self.delegation()
        self.assertEqual(self.settlements[-1][-1], "completed")
        self.assertIsNone(actions.phone.heartbeat(thread))
        self.assertIn("phone_position", str(self.model.requests[-1]))
        self.assertEqual(len(self.model.requests), 1)

    async def test_history_is_available_on_both_live_transports_without_creating_a_memory(self):
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)
        self.store.put(OWNER, kind="core_relationship", scope="person",
                       summary="Le premier dessin de Jade.", message_id="11")
        memory = self.store.search_global(query="dessin")["items"][0]
        self.store.enable(("discord", "123"))
        self.assertTrue(self.store.complete_link(("discord", "123"), self.store.begin_link(OWNER)))
        self.store.append_conversation_turn(OWNER, "person", source_platform="mobile",
            message_id="sketch", user_content="Choix du papier", assistant_content="Papier ivoire.")

        async def script(action):
            result = await action.runtime_action(json.dumps({
                "operation": "timeline_list", "target": "dessin", "value": "candidats", "offset": 0,
            }), call_id="history")
            self.assertEqual(result["items"][0]["id"], memory["id"])
            self.assertIsNone(result["items"][0]["event_date"])
            thread = await action.runtime_action(json.dumps({
                "operation": "resume_thread", "target": "papier", "value": "mobile", "offset": 0,
            }), call_id="previous-thread")
            self.assertEqual(thread["items"][0]["jade"], "Papier ivoire.")
            return "[INTENT:neutral] Je me souviens de mon premier dessin."

        self.use_model(ToolModel(script))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        other = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                     session_id="discord-native-session", generation=2, source=discord)
        for context in (self.ctx, other):
            seed = await self.bridge.prepare_context(context["owner"], context["thread_id"],
                                                     source=context.get("source"))
            self.assertIn("timeline_list", seed["instructions"])
            self.assertIn("resume_thread", seed["instructions"])
            await self.bridge.open_session(context)
            request = "Qu’est-ce qu’on sait de tes débuts ?"
            await self.transcript("user", request, 0, 1000, context=context)
            await self.delegation("timeline-" + context["session_id"], context=context)
            self.assertIn(request, self.model.requests[-1][-1]["content"])
            self.assertEqual(self.settlements[-1][-1], "completed")
        self.assertIn("timeline_list", actions.note().catalog())
        self.assertEqual(len(self.store.list_for_account(OWNER)), 1)

    async def test_live_room_choice_delegates_the_meaning_without_a_command_word(self):
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)

        async def script(action):
            result = await action.runtime_action(json.dumps({
                "operation": "room_set", "target": "", "value": destination, "offset": 0,
            }), call_id="room")
            self.assertEqual(result, {"status": "demandé", "room": destination})
            return "[INTENT:neutral] J’ai demandé le changement de pièce."

        self.use_model(ToolModel(script))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        other = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                     session_id="discord-native-session", generation=2, source=discord)
        for context, destination, request in (
            (self.ctx, "kitchen", "On retourne là où tu prépares le petit déjeuner ?"),
            (other, "dressing", "Tu peux aller là où tu ranges tes tenues sous les combles ?"),
        ):
            seed = await self.bridge.prepare_context(context["owner"], context["thread_id"],
                                                     source=context.get("source"))
            self.assertIn("ta cuisine", seed["instructions"])
            self.assertIn("dressing", seed["instructions"])
            await self.bridge.open_session(context)
            await self.transcript("user", request, 0, 1000, context=context)
            await self.delegation("room-" + context["session_id"], context=context)
            self.assertIn(request, self.model.requests[-1][-1]["content"])
            self.assertEqual(self.settlements[-1][-1], "completed")
            self.assertEqual(actions.room.current()["room"], destination)

    async def test_dressing_reads_the_new_piece_after_mobile_and_discord_live_have_started(self):
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)
        views = []
        actions.wardrobe_views = SimpleNamespace(
            read=lambda look, choice: (None, (("Essai", b"sample-view"),)) if look.proposal and choice == "" else (None, ()))
        answer = "Avec mon gilet sauge, j’essaierais bien ces bottines."
        seen = []

        async def script(action):
            result = await action.runtime_action(json.dumps({
                "operation": "body_state", "target": "", "value": "", "offset": 0,
            }), call_id="what-is-shown")
            visual = await action.runtime_action(json.dumps({
                "operation": "body_state", "target": "dressing", "value": "", "offset": 0,
            }), call_id="what-is-drawn")
            views.append((visual.images, json.dumps(visual)))
            seen.append(result["wardrobe"])
            return "[INTENT:neutral] " + answer

        self.use_model(ToolModel(script))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        discord_context = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                               session_id="discord-native-session", generation=2, source=discord)
        view = dict(outfit="winter", hair="classic", shoes="auto", jewels="drops", local=False,
                    section="shoes", proposal=None)
        event = {"version": 1, "instance": "body_test_first", "model": "r21",
                 "phase": "idle", "intent": "neutral", "visible": True}
        for n, context in enumerate((self.ctx, discord_context)):
            def show(seq, proposal):
                self.assertTrue(actions.body.report({**event, "sequence": seq,
                    "wardrobe": {**view, "proposal": proposal}}, session=self.ctx["thread_id"]))
            show(2*n+1, None)
            seed = await self.bridge.prepare_context(context["owner"], context["thread_id"],
                                                     source=context.get("source"))
            self.assertIn("body_state.wardrobe", seed["instructions"])
            await self.bridge.open_session(context)
            show(2*n+2, ["shoes", "gothic"])
            await self.transcript("user", "Et celles-là, tu en penses quoi ?", context=context)
            await self.delegation("look-" + context["session_id"], context=context)
            self.assertEqual(len(seen), n+1)
            self.assertEqual(views[-1][0], (("Essai", b"sample-view"),))
            self.assertNotIn("sample-view", views[-1][1])
            self.assertEqual(seen[-1]["wearing"]["shoes"], "Chaussons")
            self.assertEqual(seen[-1]["proposal"]["item"], "Bottines noires")
            self.assertEqual(seen[-1]["proposal"]["would_wear"]["jewels"], "Boucles rubis")
            self.assertIn("Bottines noires", str(self.model.requests[-1]))
            self.assertEqual(self.settlements[-1][-1], "completed")

    async def test_voice_dressing_uses_a_single_combination_and_only_confirms_the_next_frame(self):
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)
        answer = "J’ai demandé les bottines et les boucles."
        asked = "Garde ton pull et la broche. Ajoute les pendants et chausse tes bottines."
        pick = {"shoes": "gothic", "add": ["drops"], "bottom": "base"}
        ticket = []
        async def script(action):
            ticket.append(await action.runtime_action(json.dumps({
                "operation": "wardrobe_set", "target": "look", "value": json.dumps(pick), "offset": 0,
            }), call_id="dress"))
            return "[INTENT:neutral] " + answer

        self.use_model(ToolModel(script))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        other = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                     session_id="discord-native-session", generation=2, source=discord)
        view = dict(outfit="winter", top="winter", bottom="base", layers=["cardigan"], hair="classic",
                    shoes="auto", jewels=["brooch"], local=False, section="", proposal=None)
        event = dict(version=1, instance="body_test_first", model="r21", phase="idle", intent="neutral",
                     visible=True, canDress=True)
        thread = self.ctx["thread_id"]
        for n, context in enumerate((self.ctx, other)):
            actions.body.report(dict(event, sequence=2*n+1, wardrobe=view), session=thread)
            seed = await self.bridge.prepare_context(context["owner"], context["thread_id"], source=context.get("source"))
            self.assertIn("wardrobe_set", seed["instructions"])
            await self.bridge.open_session(context)
            await self.transcript("user", asked, context=context)
            await self.delegation("dress-" + context["session_id"], context=context)
            self.assertIn(asked, str(self.model.requests[-1]))
            self.assertEqual(ticket[-1]["status"], "demandé")
            self.assertEqual(actions.body.wardrobe()["wearing"]["jewels"], "Broche rubis")
            pending = actions.body.fitting(event["instance"], thread)
            self.assertEqual(pending["after"], "winter/winter/base/cardigan/gothic/brooch,drops")
            after = dict(view, shoes="gothic", jewels=["drops", "brooch"])
            actions.body.report(dict(event, sequence=2*n+2, wardrobe=after), session=thread)
            self.assertIsNone(actions.body.fitting(event["instance"], thread))
            self.assertEqual(actions.body.wardrobe()["wearing"]["top"], "Pull crème")
            self.assertEqual(actions.body.wardrobe()["wearing"]["shoes"], "Bottines noires")
            self.assertIn("Boucles rubis", actions.body.wardrobe()["wearing"]["jewels"])

    async def test_hairstyle_can_be_requested_during_mobile_and_discord_live_delegations(self):
        actions = self.runtime.runtime_actions = RuntimeActions(self.store)
        answer = "J’ai demandé le changement de coiffure sur le mobile."

        async def script(action):
            result = await action.runtime_action(json.dumps({
                "operation": "hairstyle_set", "target": "", "value": "floral-long-bob", "offset": 0,
            }), call_id="hairstyle")
            self.assertEqual(result, {"status": "demandé", "style": "floral-long-bob"})
            return "[INTENT:neutral] " + answer

        self.use_model(ToolModel(script))
        discord = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        discord_context = dict(self.ctx, owner="discord:123", thread_id=discord.conversation_id,
                               session_id="discord-native-session", generation=2, source=discord)
        for context in (self.ctx, discord_context):
            with self.subTest(owner=context["owner"]):
                seed = await self.bridge.prepare_context(
                    context["owner"], context["thread_id"], source=context.get("source"))
                self.assertIn("Longs ébouriffés", seed["instructions"])
                self.assertIn("Carré long", seed["instructions"])
                await self.bridge.open_session(context)
                await self.transcript("assistant", "J’ai essayé le carré et repris la coupe habituelle.",
                                      0, 500, context=context)
                request = "Remets plutôt celle que tu avais juste avant."
                await self.transcript("user", request, 600, 1000, context=context)
                delegation_id = "hairstyle-" + context["session_id"]
                await self.delegation(delegation_id, context=context)
                self.assertIn(request, self.model.requests[-1][-1]["content"])
                self.assertIn("J’ai essayé le carré", str(self.model.requests[-1][:-1]))
                spoken = [event["content"] for event in self.sent
                          if event["type"] == "session.commentary.append"
                          and event["delegation_id"] == delegation_id]
                self.assertEqual(spoken, [answer])
                self.assertEqual(self.settlements[-1][-1], "completed")
        self.assertEqual(actions.hairstyle.current()["style"], "floral-long-bob")

    async def test_native_context_reaches_backend_delegation(self):
        await self.transcript("user", "Le personnage se nomme Riku.", 0, 500)
        await self.transcript("assistant", "Riku habite à Kyoto.", 550, 1200)
        await self.transcript("user", "Cherche une idée de voyage pour lui.", 5000, 6500)
        await self.delegation(offset=6500)
        prompt = str(self.model.requests[-1])
        self.assertIn("Riku", prompt)
        self.assertIn("Kyoto", prompt)
        self.assertIn("mobile", prompt)
        self.assertEqual(self.classic, [])
        self.assertEqual(self.store.recent_conversation_turns(OWNER, "person"), [])

    async def test_a_new_question_after_native_reply_does_not_reexecute_previous_request(self):
        await self.transcript("user", "Une première demande.", 0, 500)
        await self.transcript("assistant", "La première demande est terminée.", 600, 1200)
        await self.transcript("user", "Une deuxième demande seulement.", 1300, 1600)
        await self.delegation(offset=1600)
        self.assertIn("deuxième demande", self.model.requests[-1][-1]["content"])
        self.assertNotIn("première demande", self.model.requests[-1][-1]["content"])
        self.assertIn("première demande", str(self.model.requests[-1][:-1]))

    async def test_fragment_catchup_and_no_previous_request_substitution(self):
        entered, fragments_ready = asyncio.Event(), asyncio.Event()
        self.release_events.append(fragments_ready)
        original_request_at = self.bridge._request_at

        async def after_fragments(state, offset):
            entered.set()
            await fragments_ready.wait()
            return await original_request_at(state, offset)

        # The delegation arrives first; both real transcript transactions
        # complete before reconstruction, regardless of the filesystem speed.
        self.bridge._request_at = after_fragments
        try:
            await self.delegation(offset=1500, wait=False)
            await asyncio.wait_for(entered.wait(), 3)
            await self.transcript("user", "Prépare ", 1000, 1250)
            await self.transcript("user", "un document.", 1250, 1500)
            fragments_ready.set()
            await self.finish_tasks()
        finally:
            fragments_ready.set()
            self.bridge._request_at = original_request_at
        self.assertIn("Prépare un document.", str(self.model.requests[-1]))
        await self.delegation("missing", offset=20000)
        self.assertEqual(len(self.model.requests), 1)
        self.assertEqual(self.sent[-1]["content"], "Je n'ai pas compris.")

    async def test_long_request_is_not_silently_truncated(self):
        await self.transcript("user", "question " * 600, 0, 1200)
        await self.delegation(offset=1200)
        self.assertEqual(self.model.requests, [])
        self.assertEqual(self.reservations, [])
        await self.close_and_flush("off")
        history = self.store.recent_conversation_turns(OWNER, "person")
        retained = "".join(entry["content"].removeprefix("Goldaj (mobile): ")
                           for entry in history if entry["role"] == "user")
        self.assertEqual(retained, "question " * 600)

    async def test_unavailable_delegation_does_not_fall_back_or_claim_budget_refusal(self):
        self.allowed = False
        await self.transcript("user", "Peux-tu chercher cette information ?")
        await self.delegation()
        self.assertEqual(self.model.requests, [])
        self.assertEqual(self.classic, [])
        self.assertEqual(self.sent[-1]["content"], "Je n'arrive pas à lancer cette action.")
        self.assertNotIn("budget", self.sent[-1]["content"])

    async def test_explicit_owner_l2_stays_deferred_and_core_stays_voluntary(self):
        await self.transcript("user", "Jade, retiens que nous avons finalisé le prototype.")
        await self.delegation()
        writes = tuple(self.memory._explicit_writes)
        if writes:
            await asyncio.gather(*writes)
        self.assertEqual(self.model.requests, [])
        self.assertEqual([row["kind"] for row in self.store.list_for_account(OWNER)], ["ordinary"])
        await self.transcript("user", "Jade, garde cette discussion dans tes Core Memories.", 6000, 7000)
        await self.delegation("core_proposal", 7000)
        self.assertEqual(len(self.model.requests), 1)
        self.assertEqual([row["kind"] for row in self.store.list_for_account(OWNER)], ["ordinary"])

    async def test_close_does_not_wait_for_cancel_ignoring_backend_or_emit_late_reply(self):
        entered, release = asyncio.Event(), asyncio.Event()
        self.release_events.append(release)

        class Slow(Model):
            async def complete(self, messages):
                entered.set()
                try:
                    await release.wait()
                except asyncio.CancelledError:
                    await release.wait()
                return "[INTENT:neutral] Résultat trop tardif."

        self.use_model(Slow())
        await self.transcript("user", "Une action longue.")
        await self.delegation(wait=False)
        await asyncio.wait_for(entered.wait(), 1)
        await asyncio.wait_for(self.bridge.close_session(self.ctx, "kill"), .6)
        release.set()
        await self.runtime.idle()
        await self.finish_flushes()
        self.assertFalse(any("trop tardif" in event.get("content", "") for event in self.sent))
        self.assertEqual(self.classic, [])
        self.assertIn("Une action longue", str(self.store.recent_conversation_turns(OWNER, "person")))
        self.assertTrue(any(row["state"] == "unknown" for row in self.journal_rows("live_operations")))

    async def test_playback_without_timeline_never_claims_full_delivery(self):
        await self.transcript("assistant", "Un texte reçu.", 100, 900)
        await self.bridge.observe_playback(self.ctx, {"state": "playing", "offset_ms": 900})
        await self.bridge.observe_playback(self.ctx, {"state": "drained"})
        self.assertEqual(self.published[-1]["segments"][0]["playback"], "playing")
        await self.bridge.observe_playback(self.ctx, {"state": "drained", "offset_ms": 900})
        await self.bridge.observe_playback(self.ctx, {"state": "interrupted", "offset_ms": 1500})
        self.assertEqual(self.published[-1]["segments"][0]["playback"], "drained")

    async def test_metadata_fragments_are_never_visible(self):
        await self.transcript("assistant", "[INTENT:cu", 100, 200)
        self.assertEqual(self.published[-1]["segments"], [])
        await self.transcript("assistant", "rious] Bonjour.", 200, 500)
        self.assertEqual(self.published[-1]["segments"][0]["text"], "Bonjour.")

    async def test_new_intent_metadata_survives_fragmented_live_transcripts(self):
        for index, label in enumerate(("sad", "angry", "surprised")):
            with self.subTest(intent=label):
                offset = index * 3000
                await self.transcript("user", "À toi.", offset, offset + 500)
                await self.transcript("assistant", f"[INTENT:{label[:2]}", offset + 700, offset + 800)
                self.assertTrue(all("INTENT" not in segment["text"]
                                    for segment in self.published[-1]["segments"]))
                await self.transcript("assistant", f"{label[2:]}] Une phrase sans indice.", offset + 800, offset + 1500)
                projection = [event for event in self.published if event["type"] == "live_transcript"][-1]
                self.assertEqual(projection["segments"][-1]["text"], "Une phrase sans indice.")
                self.assertEqual([event["intent"] for event in self.published if event["type"] == "live_intent"][-1], label)

    async def test_close_replays_a_batch_after_memory_commit_without_duplicates(self):
        from unittest.mock import patch
        for i in range(3):
            offset = i * 3000
            await self.transcript("user", f"Question numéro {i}.", offset, offset + 500)
            await self.transcript("assistant", f"Réponse numéro {i}.", offset + 550, offset + 1000)
        state = next(iter(self.bridge.sessions.values()))
        with patch.object(self.memory, "external_curation_eligible", return_value=True):
            with patch.object(self.bridge.journal, "commit_pairs", side_effect=sqlite3.OperationalError):
                with self.assertRaises(sqlite3.OperationalError):
                    await self.bridge._flush(state)
            self.assertEqual(self.journal_rows("live_flushes"), [])
            self.assertEqual(len(self.store.recent_conversation_turns(OWNER, "person")), 6)
            with patch.object(self.store, "append_conversation_turns",
                              wraps=self.store.append_conversation_turns) as append:
                await self.close_and_flush("off")
                self.assertEqual(append.call_count, 1)
        self.assertEqual(len(self.journal_rows("live_flushes")), 3)
        self.assertEqual(len(self.journal_rows("live_curations")), 3)
        self.assertEqual(len(self.store.recent_conversation_turns(OWNER, "person")), 6)
        self.assertEqual(self.bridge.journal.pending(), [])

    async def test_crash_recovery_keeps_input_and_never_repeats_unknown_effect(self):
        await self.transcript("user", "À conserver après une interruption du serveur.")
        context = next(iter(self.bridge.sessions.values())).context
        self.bridge.journal.claim(context, "operation-crashed", "reminder", "same-arguments")
        recovered = LiveConversationBridge(self.runtime, journal_path=self.root / "live.sqlite3")
        try:
            await recovered.prepare_context("Goldaj", self.ctx["thread_id"])
            self.assertIn("interruption du serveur", str(self.store.recent_conversation_turns(OWNER, "person")))
            state, _ = recovered.journal.claim(context, "operation-crashed", "reminder", "same-arguments")
            self.assertEqual(state, "unknown")
            with self.assertRaises(LiveJournalConflict):
                recovered.journal.claim(context, "operation-crashed", "reminder", "different-arguments")
            await recovered.prepare_context("Goldaj", self.ctx["thread_id"])
            self.assertEqual(len(self.store.recent_conversation_turns(OWNER, "person")), 2)
        finally:
            await recovered.close()

    async def test_profile_replacement_cannot_receive_old_session(self):
        old_person = self.store.account(OWNER)
        await self.transcript("user", "Le contexte de mon ancien profil.")
        with self.store._db() as db:
            db.execute("DELETE FROM identities WHERE platform=? AND account_id=?", OWNER)
        self.store.enable(OWNER)
        self.assertNotEqual(self.store.account(OWNER), old_person)
        await self.close_and_flush("off")
        self.assertEqual(self.store.recent_conversation_turns(OWNER, "person"), [])
        self.assertFalse(any(row["delta"] for row in self.journal_rows("live_events")))
        self.assertFalse(self.store.append_conversation_turn(OWNER, "person", source_platform="mobile",
            message_id="old-session", user_content="ancien", assistant_content="ancien",
            expected_person_id=old_person))

    async def test_curation_is_durable_unique_and_only_on_active_session(self):
        self.memory.curator_enabled = True
        curator = Model()
        curator.answer = '{"kind":"ordinary","summary":"Le projet de roman avance.","significance":"Projet choisi."}'
        self.memory.backend = curator
        await self.transcript("user", "Nous avons avancé sur le roman et son univers.")
        await self.transcript("assistant", "Nous avons choisi une nouvelle direction.", 1100, 1600)
        await self.close_and_flush("kill")
        self.assertEqual(curator.requests, [])
        self.assertEqual(self.journal_rows("live_curations")[0]["state"], "pending")
        self.ctx = dict(self.ctx, session_id="next_session", generation=2)
        await self.bridge.open_session(self.ctx)
        await self.finish_tasks()
        self.assertEqual(len(curator.requests), 1)
        self.assertEqual(self.journal_rows("live_curations")[0]["state"], "committed")
        self.assertTrue(self.reservations[-1].startswith("curation-"))
        self.assertEqual(self.settlements[-1][3], "completed")
        self.assertEqual(len(self.store.list_for_account(OWNER)), 1)
        await self.close_and_flush("off")
        self.ctx = dict(self.ctx, session_id="third_session", generation=3)
        await self.bridge.open_session(self.ctx)
        await self.finish_tasks()
        self.assertEqual(len(curator.requests), 1)

    async def test_deferred_memory_write_is_not_a_voice_confirmation_barrier(self):
        release, entered = asyncio.Event(), asyncio.Event()
        self.release_events.append(release)
        original = self.memory._execute_memory_action

        async def delayed(*args, **kwargs):
            entered.set()
            await release.wait()
            return await original(*args, **kwargs)

        self.memory._execute_memory_action = delayed
        writer = object.__new__(ResponsesChat)
        writer._closing = False
        writer._pending_writes = set()
        self.deferred_writers.append(writer)

        async def script(action):
            accepted = writer._queue_memory_write(action, json.dumps({
                "kind": "ordinary", "summary": "Jade choisit une écriture différée.",
                "significance": "Politique existante."}), call_id="deferred-memory")
            self.assertTrue(accepted)
            return "[INTENT:neutral] C'est enregistré dans ma mémoire."

        self.use_model(ToolModel(script))
        await self.transcript("user", "Nous avons une idée utile pour le projet.")
        await self.delegation()
        await asyncio.wait_for(entered.wait(), 1)
        self.assertEqual(self.store.list_for_account(OWNER), [])
        self.assertTrue(any("C'est enregistré" in event.get("content", "") for event in self.sent))
        await self.bridge.close_session(self.ctx, "off")
        release.set()
        if writer._pending_writes:
            await asyncio.gather(*writer._pending_writes)
        await self.finish_flushes()
        self.assertEqual(len(self.store.list_for_account(OWNER)), 1)
        self.assertEqual(self.journal_rows("live_curations"), [])

    async def test_classic_discord_and_live_delegations_share_worker_without_holding_session(self):
        entered, release = asyncio.Event(), asyncio.Event()
        self.release_events.append(release)
        active = 0
        maximum = 0

        class Serial(Model):
            async def complete(model, messages):
                nonlocal active, maximum
                model.requests.append(messages)
                active += 1
                maximum = max(maximum, active)
                try:
                    if "bloquant" in messages[-1]["content"]:
                        entered.set()
                        await release.wait()
                    return "[INTENT:neutral] Réponse unique."
                finally:
                    active -= 1

        self.use_model(Serial())
        incoming = Incoming("discord", "Alice", "message bloquant", channel="100",
                            account_id="123", message_id="discord-first", force_reply=True)
        await self.runtime.submit(incoming)
        await asyncio.wait_for(entered.wait(), 1)
        await self.transcript("user", "Une demande depuis le téléphone.")
        await self.transcript("assistant", "Je t'écoute.", 1050, 1400)
        self.assertTrue(self.published[-1]["segments"])
        await self.delegation(wait=False)
        await asyncio.sleep(.01)
        self.assertEqual(len(self.model.requests), 1)
        release.set()
        await self.finish_tasks()
        await self.runtime.idle()
        self.assertEqual(maximum, 1)
        self.assertEqual([reply.source.platform for reply in self.classic], ["discord"])
        self.assertEqual(len(self.model.requests), 2)
        self.assertTrue(all(event["session_id"] == self.ctx["session_id"] for event in self.published))

    async def test_context_limits_do_not_shorten_durable_history(self):
        for index in range(25):
            self.store.append_conversation_turn(OWNER, "person", source_platform="mobile",
                message_id="old-" + str(index), user_content="Question " + "é" * 1800,
                assistant_content="Réponse " + "à" * 1800)
        seeded = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        self.assertLessEqual(len(seeded["input"]), 128)
        upper_bound = sum(len(item["content"][0]["text"].encode("utf-8")) + 24
                          for item in seeded["input"])
        self.assertLessEqual(upper_bound, 8192)
        config = self.bridge.config.session_config(**seeded)
        self.assertLessEqual(len(config["instructions"].encode("utf-8")), 16384)
        self.assertEqual(len(self.store.recent_conversation_turns(OWNER, "person")), 50)
        self.assertTrue(all(item["role"] in ("user", "assistant", "developer") for item in seeded["input"]))
        self.assertEqual(self.model.requests, [])

    async def test_full_voice_and_tools_fit_after_supervised_preference_on_both_channels(self):
        config = LiveConfig(voice_id="voice_fixture", voice_style="friponne")
        self.bridge.config = config
        from src.jade_runtime.web_reader.service import Reader
        self.runtime.web_service = WebSearchService(None, SearchJournal(self.root / "search.jsonl"))
        self.runtime.web_service.reader = Reader(self.root / "pages.sqlite3")
        self.addAsyncCleanup(self.runtime.web_service.close)
        # The isolated preview replaces prompt_chat.txt with a much shorter template.
        prompt = "Tu es Jade. " + "Voici une consigne de test. " * 100
        rules = ((1, "debit", "global", "rapide"),) + tuple(
            (i, f"libre:essai{i}", "global", "Écoute bien. " * 77) for i in range(2, 5))
        snapshot = replace(volatile_identity(prompt), rules=rules)
        identity = SimpleNamespace(snapshot=lambda: snapshot)
        self.runtime.dialogue.identity = identity
        actions = RuntimeActions(self.store, identity=identity, trading_reader=lambda: None)
        actions.register_world_weather_reader(lambda: None)
        for i in range(23):
            actions.register_capability(Capability(f"service.test{i}", "Test", lambda: "raccordé"))
        self.runtime.runtime_actions = actions
        for i in range(15):
            self.store.append_conversation_turn(OWNER, "person", source_platform="mobile",
                message_id=f"previous-{i}", user_content="Question " + "répétée " * 90,
                assistant_content="Réponse " + "détaillée " * 90)
        discord = Incoming("discord_voice", "Test", "Ouverture", channel="700", speaker_id=123,
            account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice")
        for source in (None, discord):
            with self.subTest(discord=bool(source)):
                seed = await self.bridge.prepare_context(
                    "discord:123" if source else "Goldaj",
                    source.conversation_id if source else self.ctx["thread_id"], source=source)
                payload = (build_discord_live_config(config, **seed) if source else
                           _session_config(config.session_config(**seed, expression_decisions=True)))
                text = payload["instructions"]
                self.assertLessEqual(len(text.encode()), 16384)
                self.assertIn(prompt, text)
                self.assertIn(snapshot.style_prompt, text)
                self.assertIn(FRIPONNE_PACE_PROMPT, text)
                self.assertIn("correction de débit vocal supervisée active prévaut", text)
                self.assertEqual(text.count("Tu parles dans un salon vocal Discord"), int(bool(source)))
                messages = payload["input"]
                self.assertLessEqual(sum(len(m["content"][0]["text"].encode()) + 24
                                         for m in messages), 8192)
                self.assertEqual(messages[0]["role"], "developer")
                tools = messages[0]["content"][0]["text"]
                self.assertEqual((text + tools).count("consultation d'un lien"), 1)
                self.assertNotIn("Question ", tools)
                for tool in ("weather_status", "trading_status"):
                    self.assertEqual((text + tools).count(tool), 1)
        self.assertEqual(self.model.requests, [])

    async def test_unbounded_preferences_keep_pace_and_latest_whole_rule(self):
        rules = ((1, "debit", "global", "rapide"),) + tuple(
            (i, f"libre:essai{i}", "global", "Très bien. " * 90) for i in range(2, 23))
        snapshot = replace(volatile_identity("Jade."), rules=rules)
        self.runtime.dialogue.identity = SimpleNamespace(snapshot=lambda: snapshot)
        seed = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        text = self.bridge.config.session_config(**seed)["instructions"]
        self.assertIn("Débit vocal supervisé prioritaire", text)
        self.assertIn('"libre:essai22","preference":"' + "Très bien. " * 90 + '"', text)
        self.assertNotIn('"libre:essai2"', text)
        self.assertEqual(snapshot.rules, rules)
        self.assertIsNone(seed.style_revision)
        self.runtime.dialogue.prompt = "Jade. " * 3000
        self.runtime.dialogue.identity = None
        with self.assertRaisesRegex(ValueError, "personality"):
            await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])

    async def test_discord_native_identity_history_and_delegation_never_become_mobile_owner(self):
        source = Incoming("discord_voice", "Goldaj", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice", force_reply=True)
        context = {"owner": "discord:123", "thread_id": source.conversation_id,
                   "session_id": "discord-native-session", "generation": 2,
                   "source": source, "valid": lambda: True}
        seeded = await self.bridge.prepare_context("discord:123", source.conversation_id, source=source)
        self.assertNotIn("Application mobile privée authentifiée", seeded["instructions"])
        self.assertIsNotNone(self.store.account(("discord", "123")))
        await self.bridge.open_session(context)
        await self.transcript("user", "Mon histoire sur Discord.", context=context)
        await self.delegation("discord-delegation", context=context)
        self.assertIn("Goldaj (discord_voice)", str(self.model.requests[-1]))
        self.assertEqual(self.classic, [], "native delegation cannot emit a second classic reply")
        await self.transcript("assistant", "Je garde le bon interlocuteur.", 1100, 1600, context=context)
        await self.bridge.close_session(context, "discord_disconnected")
        await self.finish_flushes()
        history = self.store.recent_conversation_turns(("discord", "123"), "discord:700")
        self.assertIn("Mon histoire sur Discord", str(history))
        self.assertEqual(self.store.recent_conversation_turns(OWNER, "person"), [])
        again = await self.bridge.prepare_context("discord:123", source.conversation_id, source=source)
        self.assertIn("Mon histoire sur Discord", str(again["input"]))
        with self.assertRaises(ValueError):
            await self.bridge.open_session({**context, "owner": "discord:999"})
        with self.assertRaises(ValueError):
            await self.bridge.open_session({**context, "source": {"speaker_id": 123}})

    async def test_discord_recovery_restores_original_verified_routing(self):
        source = Incoming("discord_voice", "Alice", "Ouverture Live", channel="701",
            speaker_id=321, voice_session_id="discord-session-9876543210",
            conversation_id="dc-" + "b" * 32, input_modality="voice", force_reply=True)
        context = {"owner": "discord:321", "thread_id": source.conversation_id,
                   "session_id": "discord-crashed-session", "generation": 3,
                   "source": source, "valid": lambda: True}
        await self.bridge.prepare_context("discord:321", source.conversation_id, source=source)
        await self.bridge.open_session(context)
        await self.transcript("user", "Une phrase avant le redémarrage Discord.", context=context)
        recovered = LiveConversationBridge(self.runtime, journal_path=self.root / "live.sqlite3")
        try:
            await recovered.prepare_context("discord:321", source.conversation_id, source=source)
            history = self.store.recent_conversation_turns(("discord", "321"), "discord:701")
            self.assertIn("redémarrage Discord", str(history))
            self.assertEqual(self.store.recent_conversation_turns(OWNER, "person"), [])
            await recovered.prepare_context("discord:321", source.conversation_id, source=source)
            self.assertEqual(len(self.store.recent_conversation_turns(("discord", "321"), "discord:701")), 2)
        finally:
            await recovered.close()


    async def test_cross_channel_style_refresh_at_next_delegation_once(self):
        from src.jade_runtime.cognitive_identity import CognitiveIdentity
        await self.close_and_flush("off")
        identity = CognitiveIdentity(self.store, "Jade.")
        self.runtime.dialogue.identity = identity
        prepared = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        self.assertEqual(set(prepared), {"instructions", "input"})
        self.ctx = dict(self.ctx, session_id="style_session", generation=2,
                        style_revision=prepared.style_revision)
        await self.bridge.open_session(self.ctx)
        identity.feedback(Incoming("mobile", "Goldaj", "!jade-correction humour moins",
                                   channel="other_thread", message_id="cross-style"))
        # No network update or extra inference at the instant of the change.
        self.assertFalse(any(e["type"] == "session.instructions.append" for e in self.sent))
        await self.transcript("user", "Question technique.", 0, 1000)
        await self.delegation("style-1", offset=1000)
        updates = [e for e in self.sent if e["type"] == "session.instructions.append"]
        self.assertEqual(len(updates), 1)
        self.assertIn("moins de plaisanteries", updates[0]["content"])
        await self.transcript("user", "Une autre question.", 2000, 3000)
        await self.delegation("style-2", offset=3000)
        self.assertEqual(len([e for e in self.sent if e["type"] == "session.instructions.append"]), 1)
        identity.feedback(Incoming("mobile", "Goldaj", "!jade-correction effacer humour",
                                   channel="other_thread", message_id="cross-style-forget"))
        await self.transcript("user", "Dernière question.", 4000, 5000)
        await self.delegation("style-3", offset=5000)
        updates = [e for e in self.sent if e["type"] == "session.instructions.append"]
        self.assertEqual(len(updates), 2)
        self.assertIn("aucune règle supervisée", updates[-1]["content"])

    async def test_natural_supervised_write_via_live_delegation(self):
        from src.jade_runtime.cognitive_identity import CognitiveIdentity
        from src.jade_runtime.runtime_actions import RuntimeActions
        await self.close_and_flush("off")
        identity = CognitiveIdentity(self.store, "Jade.")
        self.runtime.dialogue.identity = identity
        self.runtime.runtime_actions = RuntimeActions(self.store, identity=identity)
        results = []
        async def script(action):
            result = await action.runtime_action(json.dumps({
                "operation": "feedback_set", "target": "concision.technique",
                "value": "detaillee", "offset": 0}), call_id="feedback")
            results.append(result)
            return "[INTENT:neutral] Correction enregistrée."
        self.use_model(ToolModel(script))
        seeded = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        self.assertIn("outil d'écriture", seeded["instructions"])
        self.ctx = dict(self.ctx, session_id="supervised_live", generation=2,
                        style_revision=seeded.style_revision)
        await self.bridge.open_session(self.ctx)
        await self.transcript("user", "Jade, ajoute dans ton apprentissage supervisé que je veux des réponses détaillées sur le code.", 0, 1000)
        await self.delegation("feedback-live", offset=1000)
        self.assertEqual(results[0]["status"], "enregistré")
        self.assertIn("sujets techniques", identity.snapshot().style_prompt)
        updates = [e for e in self.sent if e["type"] == "session.instructions.append"]
        self.assertEqual(len(updates), 1)
        self.assertIn("réponses plus détaillées", updates[0]["content"])
        self.assertEqual(self.classic, [])

    async def test_freeform_preference_from_native_live_and_replacement(self):
        from src.jade_runtime.cognitive_identity import CognitiveIdentity
        from src.jade_runtime.runtime_actions import RuntimeActions
        await self.close_and_flush("off")
        identity = CognitiveIdentity(self.store, "Jade.")
        self.runtime.dialogue.identity = identity
        self.runtime.runtime_actions = RuntimeActions(self.store, identity=identity)
        values = ["Taquiner Goldaj quand il perd une partie, sauf s'il paraît contrarié.",
                  "Taquiner Goldaj une seule fois après une défaite amusante, sans insister."]
        results = []
        async def script(action):
            result = await action.runtime_action(json.dumps({
                "operation": "feedback_set", "target": "libre:taquinerie-jeu.global",
                "value": values[len(results)], "offset": 0}), call_id="free-feedback")
            results.append(result)
            return "[INTENT:neutral] Correction enregistrée."
        self.use_model(ToolModel(script))
        seeded = await self.bridge.prepare_context("Goldaj", self.ctx["thread_id"])
        self.assertIn("préférences comportementales libres", seeded["instructions"])
        self.ctx = dict(self.ctx, session_id="free_feedback_live", generation=2,
                        style_revision=seeded.style_revision)
        await self.bridge.open_session(self.ctx)
        await self.transcript("user", "Taquine-moi un peu plus souvent quand on joue, sauf si je suis contrarié.", 0, 1000)
        await self.delegation("free-feedback-one", offset=1000)
        self.assertEqual(results[0]["status"], "enregistré")
        self.assertIn(values[0], identity.snapshot().style_prompt)
        updates = [e["content"] for e in self.sent if e["type"] == "session.instructions.append"]
        self.assertTrue(updates)
        self.assertIn(values[0], "".join(updates))
        self.assertTrue(all(len(item.encode("utf-8")) <= 440 for item in updates))
        self.assertIn("Fin de la révision supervisée", updates[-1])
        first_count = len(updates)
        await self.transcript("assistant", "Compris, je vais te taquiner un peu plus.", 1100, 1500)
        await self.transcript("user", "Finalement une seule fois par partie, c'est assez.", 2000, 3000)
        await self.delegation("free-feedback-two", offset=3000)
        self.assertEqual(results[1]["status"], "enregistré")
        self.assertEqual(len(identity.snapshot().rules), 1)
        updates = [e["content"] for e in self.sent if e["type"] == "session.instructions.append"]
        self.assertIn(values[1], "".join(updates[first_count:]))
        self.assertNotIn(values[0], "".join(updates[first_count:]))
        self.assertEqual(self.classic, [])

    async def test_live_rules_beyond_four_changes_and_after_instruction_budget(self):
        from src.jade_runtime.cognitive_identity import CognitiveIdentity
        identity = CognitiveIdentity(self.store, "Jade.")
        self.runtime.dialogue.identity = identity
        actions = self.runtime.runtime_actions = RuntimeActions(self.store, identity=identity)
        state = next(iter(self.bridge.sessions.values()))
        async def run(op, target="", value="", offset=0):
            incoming = Incoming("mobile", "Goldaj", "Adopte ce comportement durable.",
                                message_id="registry-" + str(len(self.sent)) + target)
            return await actions.for_turn(incoming)(json.dumps(dict(
                operation=op, target=target, value=value, offset=offset)))
        for i in range(10):
            value = "Préfère des réponses courtes pour le projet " + str(i) + "."
            target = f"libre:projet-{i}.global"
            feedback = await run("feedback_set", target, value)
            self.assertEqual(feedback["status"], "enregistré")
            before = len(self.sent)
            self.assertEqual(await self.bridge._refresh_style(state, self.send, str(i)), (True, ""))
            self.assertIn(value, "".join(e["content"] for e in self.sent[before:]))
        self.assertLessEqual(state.append_bytes, 16384)
        self.assertTrue(all(len(e["content"].encode()) <= 440 for e in self.sent))
        page = await run("cognitive_state")
        self.assertEqual(page["total_rules"], 10)
        end = await run("cognitive_state", offset=page["next_offset"])
        self.assertIsNone(end["next_offset"])
        self.assertEqual(len({r["key"] for r in page["rules"] + end["rules"]}), 10)
        state.append_bytes = 16384
        await run("feedback_forget", "libre:projet-2.global")
        before = len(self.sent)
        ready, note = await self.bridge._refresh_style(state, self.send, "full")
        self.assertTrue(ready)
        self.assertIn("cognitive_state", note)
        self.assertEqual(len(self.sent), before)
        self.assertEqual((await run("cognitive_state", "projet-2"))["rules"], [])
        self.assertEqual((await run("cognitive_state", "projet-9"))["matching_rules"], 1)

    async def test_live_committed_recall_mobile_and_discord_without_reopening(self):
        source = Incoming("discord_voice", "Alice", "Ouverture Live", channel="700",
            speaker_id=123, account_id="123", voice_session_id="discord-session-0123456789",
            conversation_id="dc-" + "a" * 32, input_modality="voice", force_reply=True)
        discord = dict(owner="discord:123", thread_id=source.conversation_id,
                       session_id="discord-recall", generation=2, source=source)
        self.store.enable(("discord", "123"))
        await self.bridge.open_session(discord)
        writer = object.__new__(ResponsesChat)
        writer._closing, writer._pending_writes = False, set()
        self.deferred_writers.append(writer)
        for context, key, kind, fact in (
                (self.ctx, OWNER, "core_self", "Jade aime les érables violets."),
                (discord, ("discord", "123"), "core_relationship", "Alice collectionne les grenats.")):
            with self.subTest(kind=kind):
                results = []
                async def script(action):
                    if not results:
                        call = {"type": "function_call", "name": "jade_save_memory",
                                "call_id": kind, "arguments": json.dumps({
                                    "kind": kind, "summary": fact, "significance": "Repère personnel."})}
                        output = await writer._prepare_tool_outputs({"output": [call]}, action)
                        results.append(json.loads(output[0]["output"]))
                    else:
                        results.append(await action.search(json.dumps(dict(
                            query="", level="3", kind=kind, cursor=0, limit=5))))
                    return "[INTENT:neutral] Voilà."
                self.use_model(ToolModel(script))
                await self.transcript("user", "Je te propose un souvenir important.", context=context)
                await self.delegation(kind + "-first", context=context)
                await self.finish_tasks()
                if writer._pending_writes:
                    await asyncio.gather(*writer._pending_writes)
                self.assertIn(results[0]["status"], ("enregistré", "en attente"))
                await self.transcript("assistant", "Voilà.", 1200, 1800, context=context)
                await self.transcript("user", "Et ce dernier détail ?", 2100, 3000, context=context)
                await self.delegation(kind + "-next", offset=3000, context=context)
                self.assertIn(fact, str(self.model.requests[-1]))
                row = next(r for r in results[1]["items"] if r["summary"] == fact)
                self.assertEqual(row["source_platform"], key[0])
                self.assertTrue(row["created_at"])
                self.assertEqual(len(self.model.requests), 2)
        self.assertEqual(self.classic, [])
        await self.bridge.close_session(discord, "off")

    async def test_live_memory_same_session_persisted_turn_forgetting_and_failure(self):
        from unittest.mock import patch
        state = next(iter(self.bridge.sessions.values()))
        incoming = Incoming("mobile", "Goldaj", "Retiens que mon sac est turquoise.",
                            message_id="ordinary-live", live_since=state.opened_at)
        result = await self.memory.command(incoming)
        self.assertIn(result.text, ("C'est enregistré.", "L’enregistrement est en cours."))
        if self.memory._explicit_writes:
            await asyncio.gather(*self.memory._explicit_writes)
        self.store.append_conversation_turn(OWNER, "person", source_platform="microphone",
            message_id="turn-live", user_content="Une ville.", assistant_content="Poitiers.")
        other = replace(incoming, text="Et le dernier détail ?")
        fresh = await self.memory.context_for(other)
        self.assertIn("turquoise", fresh)
        self.assertIn("Poitiers", fresh)
        self.assertIn("écriture confirmée", fresh)
        row = next(r for r in fresh.rows if r["level"] == "2")
        self.assertTrue(self.store.delete_memory(OWNER, row["id"]))
        self.assertNotIn("turquoise", await self.memory.context_for(other))
        with patch.object(self.store, "put_requested_ordinary", return_value="profile_changed"):
            failed = await self.memory.command(replace(incoming, message_id="failed-live"))
        self.assertIn("pas pu", failed.text)

    async def test_failed_live_tool_does_not_forward_speculative_confirmation(self):
        from unittest.mock import AsyncMock
        writer = object.__new__(ResponsesChat)
        writer._closing, writer._pending_writes = False, set()
        writer.settings = SimpleNamespace(model="offline", max_completion_tokens=1024)
        self.deferred_writers.append(writer)
        call = {"type": "function_call", "name": "jade_save_memory", "call_id": "write",
                "arguments": json.dumps({"kind": "ordinary", "summary": "Fait.", "significance": ""})}
        writer._create = AsyncMock(return_value={"output": [call], "output_text": "C'est enregistré."})
        async def failed(_):
            return {"status": "échec"}
        failed.live_commit = True
        response = await writer.complete_with_tools([], failed)
        self.assertIn("pas pu", response)
        self.assertEqual(writer._create.await_count, 1)

    async def test_ambiguous_style_append_not_retried_or_replayed(self):
        from src.jade_runtime.cognitive_identity import CognitiveIdentity
        from src.jade_runtime.live_provider import LiveProviderError
        identity = CognitiveIdentity(self.store, "Jade.")
        self.runtime.dialogue.identity = identity
        state = next(iter(self.bridge.sessions.values()))
        identity.feedback(Incoming("mobile", "Goldaj", "!jade-correction humour moins",
                                   message_id="failure-style"))
        attempts = []
        async def failing_send(event):
            attempts.append(event["type"])
            raise LiveProviderError("synthetic_style_error", ambiguous=True)
        ready, note = await self.bridge._refresh_style(state, failing_send, "d1")
        self.assertTrue(ready)
        self.assertIn("cognitive_state", note)
        self.assertNotIn("prochaine session", note)
        ready, note = await self.bridge._refresh_style(state, failing_send, "d2")
        self.assertTrue(ready)
        self.assertEqual(note, "")
        self.assertEqual(attempts, ["session.instructions.append"])
        self.assertIn("moins de plaisanteries", identity.snapshot().style_prompt)


    async def test_observed_times_survive_delayed_flush_and_replayed_event(self):
        from unittest.mock import patch
        from src.jade_runtime.memory_time import render_history
        user_time = "2026-11-29T11:34:56.000000+00:00"
        jade_time = "2026-11-29T11:35:01.000000+00:00"
        with patch("src.jade_runtime.live_bridge.utc_now", return_value=user_time):
            event = await self.transcript("user", "Quartz de test.", eid="timestamp-user")
        with patch("src.jade_runtime.live_bridge.utc_now", return_value=jade_time):
            await self.transcript("assistant", "Quartz retenu.", 1100, 1700)
        with patch("src.jade_runtime.live_bridge.utc_now", return_value="2026-11-29T12:00:00.000000+00:00"):
            await self.bridge.handle_event(event, self.ctx, self.send)
        await self.close_and_flush("off")
        history = self.store.recent_conversation_turns(OWNER, "person", include_timestamps=True)
        self.assertEqual(len(history), 2)
        self.assertEqual([x["observed_at"] for x in history], [user_time, jade_time])
        self.assertEqual(history[0]["saved_at"], history[1]["saved_at"])
        self.assertNotEqual(history[0]["saved_at"], user_time)
        self.assertIn("11:34:56+00:00", render_history(history[0])["content"])
        self.assertIn("11:35:01+00:00", render_history(history[1])["content"])
        rows = self.store.search_global(query="Quartz", level="1")["items"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["user_observed_at"], user_time)
        self.assertEqual(rows[0]["assistant_observed_at"], jade_time)


if __name__ == "__main__":
    unittest.main()


class LiveJournalAuditTests(unittest.TestCase):
    def test_delayed_workers_cannot_repopulate_redacted_session(self):
        from src.jade_runtime.live_bridge import LiveJournal, _key
        with tempfile.TemporaryDirectory() as directory:
            journal = LiveJournal(Path(directory).resolve() / "live.sqlite3")
            ctx = {"owner": "Goldaj", "thread_id": "thread_audit", "session_id": "audit_session",
                   "generation": 1}
            journal.open(ctx, "person-before")
            self.assertEqual(journal.claim(ctx, "op1", "request", "hash")[0], "new")
            journal.redact(ctx)
            raw = {"type": "session.input_transcript.delta", "event_id": "late",
                   "delta": "private fixture", "start_ms": 1, "end_ms": 2}
            self.assertTrue(journal.event(ctx, raw, retain=True))
            journal.finish("op1", "committed", {"text": "late private result"}, retain=True)
            journal.queue_curation(ctx, "person-before", "pair", "private question", "private answer")
            self.assertEqual(journal.chunks(_key(ctx))[0]["delta"], "")
            self.assertEqual(journal.claim(ctx, "op1", "request", "hash"), ("committed", {}))
            self.assertEqual(journal.pending_curations("person-before", 10), [])
