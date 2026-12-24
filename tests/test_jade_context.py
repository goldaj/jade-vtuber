"""Regression coverage for whole-turn packing and DEV-091, without paid calls."""
from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from src.jade_runtime.cognitive_identity import volatile_identity
from src.jade_runtime.context_budget import (CURRENT, ContextJournal, ContextOverflow,
                                             SHARES, fits, wire)
from src.jade_runtime.context_dashboard import dashboard
from src.jade_runtime.context_policy import select_rules
from src.jade_runtime.context_requests import guard_request, read_result
from src.jade_runtime.context_working import WorkingSet, allocate
from src.jade_runtime.dialogue import REPLY_LENGTH_PROMPT, Dialogue
from src.jade_runtime.live_bridge import _opening_instructions
from src.jade_runtime.live_config import LiveConfig
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.recall_signals import DAY, utility
from src.jade_runtime.responses_chat import ResponsesChat
from src.jade_runtime.runtime_actions import RuntimeActions
from src.jade_runtime.semantic_recall import SemanticIndex

OWNER = ("microphone", "goldaj")


def question(text="Jade, tu te souviens du volcan ?", channel="a"):
    return Incoming("mobile", "Goldaj", text, channel=channel, force_reply=True)


def pairs(n=24):
    return [entry for i in range(n) for entry in
            ({"role": "user", "content": f"Choix {i}, je valide le dessin."},
             {"role": "assistant", "content": f"Voici la réponse {i}."})]


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.journal = ContextJournal(2)
        self.plan = self.journal.begin("mobile", model="test")
        token = CURRENT.set(self.plan)
        self.addCleanup(CURRENT.reset, token)

    def test_caps_real_usage_calibration_and_eviction(self):
        self.assertEqual(sum(SHARES.values()), 100)
        self.assertEqual(self.plan.available + self.plan.output + self.plan.margin, self.plan.limit)
        self.assertEqual(self.plan.output, 4096)
        self.plan.request("un essai")
        self.plan.usage({"input_tokens": 700, "output_tokens": 200,
                         "output_tokens_details": {"reasoning_tokens": 30},
                         "input_tokens_details": {"cached_tokens": 40}})
        self.plan.finish()
        req = self.journal.view()["turn"]["requests"][0]
        self.assertEqual((req["cached"], req["reasoning"]), (40, 30))
        self.assertGreater(self.journal.begin("mobile", model="test").margin, self.plan.margin)
        self.assertEqual(self.journal.begin("mobile", model="other").margin, self.plan.margin)
        for _ in range(2):
            self.journal.begin("discord_voice").finish()
        self.assertIsNone(self.journal.view(key=self.plan.receipt_id)["turn"])

    def test_whole_rules_owner_control_relevance_and_reversibility(self):
        rules = ((1, "debit", "global", "rapide"),
                 (2, "libre:mine", "global", "Pour le volcan, mentionne sa cheminée."),
                 (3, "libre:mine2", "global", "Pour le volcan, mentionne sa cheminée.")) + tuple(
            (i, f"libre:voix{i}", "global", f"Si tu décris le tableau {i}, " + "un exemple " * 60)
            for i in range(4, 45))
        text, chosen = select_rules(rules, "la cheminée du volcan", 3200, live=True, plan=self.plan)
        self.assertLessEqual(len(text.encode()), 3200)
        self.assertIn("Débit vocal supervisé prioritaire", text)
        self.assertIn("libre:voix44", text)
        self.assertIn("libre:mine2", text)
        self.assertNotIn('"libre:mine"', text)
        self.assertLess(len(chosen), len(rules))
        self.assertEqual(len(rules), 44)
        self.assertNotIn("tableau", wire(self.plan.snapshot()))

    def test_live_preserves_both_channel_contracts_and_newest_correction(self):
        config = LiveConfig(voice_id="voice_fixture", voice_style="friponne")
        rules = ((1, "debit", "global", "rapide"),) + tuple(
            (i, f"libre:regle{i}", "global", f"Cas {i} " + "école " * 135)
            for i in range(2, 70))
        identity = replace(volatile_identity("Jade personnelle"), rules=rules)
        for channel in ("mobile", "discord_voice"):
            msg = Incoming(channel, "Goldaj", "Jade")
            ins, note, rev = _opening_instructions(config, identity, msg, "")
            rendered = config.render_instructions(ins)
            self.assertIn("Jade personnelle", rendered)
            self.assertIn(REPLY_LENGTH_PROMPT, rendered)
            self.assertIn("libre:regle69", rendered)
            self.assertIn("Débit vocal supervisé prioritaire", rendered)
            self.assertEqual("Tu parles dans un salon vocal Discord" in rendered, channel == "discord_voice")
            self.assertLessEqual(len(rendered.encode()), 16384)
            self.assertLessEqual(len(note.encode()), 7900)
            self.assertIsNone(rev)

    def test_notes_are_incremental_scoped_and_do_not_resurrect(self):
        working = WorkingSet()
        original = pairs()
        frags = working.fragments(original, "nouveau sujet", self.plan)
        self.assertIn("je valide", frags[0].messages[0]["content"])
        self.assertEqual(frags[0].messages[0]["role"], "user")
        with patch("src.jade_runtime.context_working._extract", side_effect=AssertionError):
            working.fragments(original, "nouveau sujet", self.plan)
        selected = allocate(frags, self.plan, 176, live=True)
        self.assertEqual(len(selected), 1)
        self.assertEqual(len(selected[0].messages), 2)
        self.assertIn("réponse 23", selected[0].messages[-1]["content"])
        working.fragments([], "suite", self.plan)
        self.assertFalse(working._notes)
        self.assertEqual(len(original), 48)

    def test_large_tool_result_is_pageable_and_reasoning_intact(self):
        message = {"role": "user", "content": "Total et dernière ligne"}
        reasoning = {"type": "reasoning", "encrypted_content": "opaque-test-content"}
        call = {"type": "function_call", "name": "jade_runtime_action", "call_id": "id",
                "arguments": "{}"}
        payload = {"status": "ok", "items": [{"ticker": "SYM" + str(i), "prix": i} for i in range(5000)],
                   "account": {"total_net_pnl": "125.44", "currency": "USD"}}
        result = {"type": "function_call_output", "call_id": "id", "output": wire(payload)}
        params = dict(input=[message, reasoning, call, result], model="test", max_output_tokens=2048, tools=[])
        guard_request(params)
        self.assertTrue(fits(wire(params), self.plan.available))
        self.assertEqual(params["input"][:3], [message, reasoning, call])
        self.assertEqual(params["input"][3]["call_id"], "id")
        first = json.loads(params["input"][-1]["output"])
        self.assertIn("total_net_pnl", str(first))
        self.assertTrue(first["next_offset"])
        self.assertIn("jade_read_result", str(params["tools"]))
        more = read_result(wire({"ref": first["ref"], "filter": "SYM4999", "offset": 0}))
        self.assertIn("SYM4999", wire(more))
        self.assertEqual(len(json.loads(result["output"])["items"]), 5000)

    def test_web_continuations_borrow_space_without_refilling_history_or_live(self):
        question = {"role": "user", "content": "Compare les dernières sources."}
        params = dict(input=[question], model="test", max_output_tokens=4096,
                      tools=[{"name": "jade_web_search"}])
        guard_request(params)
        self.assertEqual(self.plan.limit, 16_384)
        items = [question]
        for i, name in enumerate(("jade_web_search", "jade_runtime_action", "jade_web_repository",
                                  "jade_search_memory", "jade_web_read", "jade_read_result")):
            items.extend([
                dict(type="reasoning", encrypted_content="opaque-" * 860),
                dict(type="function_call", call_id=str(i), name=name, arguments="{}"),
                dict(type="function_call_output", call_id=str(i),
                     output=wire({"texte": "contenu de la source " * 245 + str(i)}))])
        guard_request(params := dict(params, input=items))
        self.assertEqual(params["input"], items)
        self.assertEqual((self.plan.limit, params["max_output_tokens"]), (65_536, 4096))
        self.assertEqual(self.plan.available + self.plan.output + self.plan.margin, self.plan.limit)
        self.assertEqual(self.plan.events["tool_budget_expanded"], 1)
        self.assertTrue(fits(wire(params), self.plan.available))
        self.assertFalse(self.plan.pages)
        self.assertEqual(self.journal.begin("mobile").limit, 16_384)
        for mode, limit in (("delegated", 12_000), ("live", 24_576)):
            pinned = self.journal.begin("mobile", mode, limit=limit)
            pinned.expand_for_tools()
            self.assertEqual(pinned.limit, limit)

    def test_extreme_tool_pressure_keeps_the_latest_text_and_never_orphans_a_write(self):
        items = [{"role": "user", "content": "Garde ma note et lis la fin."}]
        names = ["jade_save_memory", "jade_web_watch", "jade_search_memory", "jade_read_result"] + [
            "jade_web_read"] * 8
        for i, name in enumerate(names):
            items.extend([
                dict(type="reasoning", encrypted_content="x" * 24_000),
                dict(type="function_call", name=name, call_id=str(i), arguments="{}"),
                dict(type="function_call_output", call_id=str(i), output=wire({"texte": "lu " * 1000}))])
        params = dict(input=items, model="test", max_output_tokens=4096, tools=[])
        guard_request(params)
        kept = params["input"]
        self.assertEqual(kept[:3], items[:3])
        self.assertEqual(kept[4:6], items[4:6])
        self.assertEqual(kept[-3:], items[-3:])
        self.assertGreater(self.plan.events["prior_lookups_omitted"], 0)
        self.assertTrue(fits(wire(params), self.plan.available))
        for index in range(1, len(kept), 3):
            self.assertEqual(kept[index]["type"], "reasoning")
            self.assertEqual(kept[index+1]["call_id"], kept[index+2]["call_id"])

    def test_impossible_mandatory_input_stops_before_transport(self):
        with self.assertRaises(ContextOverflow):
            guard_request(dict(input=[{"role": "system", "content": "long " * 35000},
                                      {"role": "user", "content": "Bonjour"}],
                               model="test", max_output_tokens=2048))
        self.assertEqual(self.plan.status, "limite locale")

    @patch("src.jade_runtime.context_budget._encoding", None)
    def test_default_can_lend_extra_tokens_without_cutting_the_question(self):
        question = {"role": "user", "content": "é" * 18000}
        params = dict(input=[question], model="test", max_output_tokens=4096)
        guard_request(params)
        self.assertEqual(params["input"], [question])
        self.assertLess(params["max_output_tokens"], 4096)
        self.assertGreaterEqual(params["max_output_tokens"], 2048)
        self.assertTrue(fits(wire(params), self.plan.available))
        self.assertEqual(self.plan.available + self.plan.margin + self.plan.output, 16384)

    def test_only_the_extra_output_budget_can_be_lent_to_mandatory_messages(self):
        plan = self.journal.begin("mobile", output_tokens=8192)
        params = dict(input=[{"role": "system", "content": "Contexte utile. " * 1900},
                             {"role": "user", "content": "Bonjour"}],
                      model="test", max_output_tokens=8192)
        guard_request(params, plan)
        self.assertLess(params["max_output_tokens"], 8192)
        self.assertGreaterEqual(params["max_output_tokens"], 2048)
        self.assertEqual(plan.output, params["max_output_tokens"])
        self.assertTrue(fits(wire(params), plan.available))
        self.assertEqual(plan.available + plan.margin + plan.output, plan.limit)
        self.assertEqual(8192 - plan.output, plan.events["output_lent"])
        self.assertEqual(self.plan.output, 4096)

    def test_live_cost_requires_observed_split(self):
        live = self.journal.begin("mobile", "live")
        live.finish()
        self.journal.update_live(live.receipt_id, usage={"seconds": 60})
        self.assertIsNone(self.journal.view()["turn"]["cost_usd"])
        self.journal.update_live(live.receipt_id, usage={"seconds": 60, "active_seconds": 30, "paused_seconds": 30})
        self.assertAlmostEqual(self.journal.view()["turn"]["cost_usd"], .035)
        self.journal.update_live(live.receipt_id, usage={"seconds": 61})
        self.assertIsNone(self.journal.view()["turn"]["cost_usd"])


class DialogueTests(unittest.IsolatedAsyncioTestCase):
    async def test_result_pages_are_isolated_across_calls_and_do_not_repeat_the_action(self):
        body = {"details": {"items": [{"ticker": "SYM" + str(i)} for i in range(3300)],
                            "account": {"total_net_pnl": "125.44"}}}
        for streaming in (False, True):
            with self.subTest(streaming=streaming):
                requests = []
                action = SimpleNamespace(write_enabled=False, runtime_action=AsyncMock(return_value=body))

                async def stream(response):
                    yield {"type": "response.completed", "response": response}

                async def create(**params):
                    requests.append(params)
                    self.assertTrue(fits(wire(params), 13517))
                    if len(requests) == 1:
                        name, arguments = "jade_runtime_action", {"operation": "trading_status"}
                    elif len(requests) == 2:
                        first = json.loads(params["input"][-1]["output"])
                        self.assertIn("total_net_pnl", wire(first))
                        name = "jade_read_result"
                        arguments = {"ref": first["ref"], "filter": "SYM3299", "offset": 0}
                    else:
                        self.assertIn("SYM3299", params["input"][-1]["output"])
                        result = {"status": "completed", "output": [], "output_text": "Dernière ligne."}
                        return stream(result) if streaming else result
                    call = {"type": "function_call", "name": name, "arguments": wire(arguments),
                            "call_id": "step" + str(len(requests))}
                    result = {"status": "completed", "output": [call]}
                    return stream(result) if streaming else result

                chat = ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)),
                                     SimpleNamespace(model="test", reasoning_effort="low",
                                                     max_completion_tokens=2048))
                initial = [{"role": "user", "content": "La dernière ligne ?"}]
                if streaming:
                    reply = "".join([x async for x in chat.complete_stream_with_tools(initial, action)])
                else:
                    reply = await chat.complete_with_tools(initial, action)
                self.assertEqual(reply, "Dernière ligne.")
                self.assertEqual(len(requests), 3)
                action.runtime_action.assert_awaited_once()
                self.assertIsNone(CURRENT.get())
                self.assertNotIn("SYM3299", wire(read_result(requests[-1]["input"][-2]["arguments"])))

    async def test_no_role_promotion_no_call_on_oversize_and_parallel_isolation(self):
        calls = []

        async def answer(messages):
            calls.append(messages)
            await asyncio.sleep(.01)
            self.assertEqual(CURRENT.get().source, "mobile")
            return "OK"

        dialogue = Dialogue(SimpleNamespace(complete=answer), "Tu es Jade.", selective_context=True)
        history = pairs(40)
        await asyncio.gather(
            dialogue.respond(question(channel="a"), history_messages=history, memory_context="ancienne note A"),
            dialogue.respond(question("Jade, un autre fil", "b")))
        self.assertEqual(len(calls), 2)
        a = next(c for c in calls if "volcan" in c[-1]["content"])
        b = next(c for c in calls if "autre fil" in c[-1]["content"])
        self.assertNotIn("ancienne note A", a[0]["content"])
        self.assertIn("ancienne note A", str(a[1:]))
        self.assertNotIn("ancienne note A", str(b))
        self.assertIn("Choix 39", str(a))
        self.assertLess(len(a), 30)
        self.assertIsNone(CURRENT.get())
        dialogue.prompt = "Jade. " * 24000
        reply = await dialogue.respond(question())
        self.assertEqual(reply.text, "Mon contexte est trop petit. Achète moi un meilleur PC.")
        self.assertEqual(len(calls), 2)

    async def test_real_adapter_measures_every_call_and_preserves_catalog(self):
        call = {"type": "function_call", "call_id": "tool-id", "name": "jade_runtime_action",
                "arguments": wire({"operation": "weather_status", "target": "", "value": "", "offset": 0})}
        create = AsyncMock(side_effect=[
            {"status": "completed", "output": [call], "usage": {"input_tokens": 1100, "output_tokens": 32}},
            {"status": "completed", "output": [], "output_text": "[INTENT:neutral] Soleil.",
             "usage": {"input_tokens": 1200, "output_tokens": 25}},
        ])
        chat = ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)),
                             SimpleNamespace(model="test", reasoning_effort="low", max_completion_tokens=2048))
        dialogue = Dialogue(chat, "Jade.")
        actions = RuntimeActions()
        actions.register_world_weather_reader(AsyncMock(return_value={"condition": "sun"}))
        msg = question("Et dehors, c'est comment ?")
        answer = await dialogue.respond(msg, runtime_action=actions.for_turn(msg), runtime_note=actions.note(msg))
        self.assertEqual(answer.text, "Soleil.")
        turn = dialogue.context_journal.view()["turn"]
        self.assertEqual([r["input"] for r in turn["requests"]], [1100, 1200])
        self.assertIn("jade_runtime_action", turn["tools"])
        self.assertEqual(turn["events"]["tool_requests"], 1)
        self.assertIn("weather_status", str(create.await_args_list[0]))
        guide = await actions.for_turn(msg)(wire({"operation": "capabilities", "target": "guide:meteo",
                                                 "value": "", "offset": 0}))
        self.assertIn("Open-Meteo", guide["guide"])
        self.assertNotIn("dehors", wire(turn))


class MemorySignalsTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = MemoryStore(Path(tmp.name) / "memory.sqlite3")
        self.store.enable(OWNER)
        self.store.put(OWNER, kind="ordinary", scope="person",
                       summary="Le volcan abrite une cheminée basaltique.")
        self.ref = self.store.list_for_account(OWNER)[0]["id"]
        self.ledger = self.store.recall_ledger
        self.service = MemoryService(self.store, object())
        self.addAsyncCleanup(self.service.close)

    async def test_warmup_does_not_block_lexical_recall_or_outlive_close(self):
        started, release = asyncio.Event(), asyncio.Event()
        loop = asyncio.get_running_loop()

        def delayed_index(ledger):
            loop.call_soon_threadsafe(started.set)
            asyncio.run_coroutine_threadsafe(release.wait(), loop).result(timeout=5)

        with patch.object(SemanticIndex, "open", side_effect=delayed_index) as opening:
            self.service.start_index()
            self.service.start_index()
            try:
                await asyncio.wait_for(started.wait(), 2)
                self.assertIn("basaltique", await self.service.context_for(question()))
                self.assertFalse(self.service._opening_index.done())
                opening.assert_called_once()
            finally:
                release.set()
                await self.service.close()
        self.assertTrue(self.service._opening_index.done())
        self.assertIsNone(self.ledger.listener)

    def test_counts_expire_and_observation_alone_has_no_bonus(self):
        now = datetime.now(timezone.utc).timestamp()
        def example(days, consulted, used):
            self.ledger.append([(self.ref, str(days), 1, consulted, used)], now=now - DAY * days)
            return self.ledger.windows(now=now)[self.ref]
        self.assertEqual(utility(example(0, 0, 0)), (0, 0))
        self.assertLess(utility(example(3, 1, 0))[0], 0)
        self.assertGreater(utility(example(14, 1, 1))[0], 0)
        windows = example(31, 1, 1)
        self.assertEqual([windows[d]["loaded"] for d in (1, 7, 30)], [1, 2, 3])

    async def test_exact_recall_of_recent_turn_is_not_injected_twice(self):
        stored = "Goldaj (mobile): Le point culminant du belvédère"
        answer = "Le belvédère est à midi."
        self.assertTrue(self.store.append_conversation_turn(
            OWNER, "person", source_platform="mobile", message_id="n1",
            user_content=stored, assistant_content=answer))
        source = question("Jade et le belvédère ?")
        hints = await self.service.context_for(source)
        self.assertIn(answer, hints)
        model = AsyncMock(return_value="OK")
        dialogue = Dialogue(SimpleNamespace(complete=model), "Jade.")
        history = [{"role": "user", "content": stored}, {"role": "assistant", "content": answer}]
        await dialogue.respond(source, memory_context=hints.with_annex("Suite sur Discord."),
                               history_messages=history)
        self.assertEqual(str(model.await_args).count(answer), 1)
        self.assertIn("Suite sur Discord.", str(model.await_args))
        self.assertIn("déjà dans le dialogue", wire(dialogue.context_journal.view()))

    async def test_recall_consult_delivery_vote_and_forgetting(self):
        source = question()
        hints = await self.service.context_for(source)
        self.assertFalse(self.ledger.windows())
        answer = AsyncMock(return_value="Sa cheminée basaltique est fascinante.")
        dialog = Dialogue(SimpleNamespace(complete=answer), "Tu es Jade.")
        reply = await dialog.respond(source, memory_context=hints)
        self.assertFalse(self.ledger.windows())
        await self.service.remember_turn(source, reply)
        await asyncio.gather(*self.service._receipts)
        w = self.ledger.windows()[self.ref][1]
        self.assertEqual((w["loaded"], w["consulted"], w["used"]), (1, 0, 1))
        self.assertIn("basaltique", await self.service.context_for(question("Bonjour Jade")))
        runtime = SimpleNamespace(dialogue=dialog, memory_service=self.service)
        turn = (await dashboard(runtime, {}))["turn"]
        choice = next(c for c in turn["choices"] if "ref" in c)
        self.assertIn("basaltique", choice["excerpt"])
        request = {"key": turn["key"], "ref": choice["ref"], "feedback": -1}
        updated = await dashboard(runtime, request)
        self.assertIn('"feedback":-1', wire(updated))
        self.assertLess(utility(self.ledger.windows()[self.ref])[0], 0)
        await dashboard(runtime, {**request, "feedback": 0})
        self.assertTrue(self.store.delete_memory(OWNER, self.ref))
        self.assertNotIn(self.ref, self.ledger.windows())
        self.assertNotIn("basaltique", wire(await dashboard(runtime, {})))
        with self.assertRaises(LookupError):
            await dashboard(runtime, request)
        self.ledger.append(reply.recall_receipt)
        self.assertFalse(self.ledger.windows())

    def test_index_is_incremental_and_cannot_resurrect_deleted_rows(self):
        class Vector:
            def astype(self, dtype):
                return self
            def tobytes(self):
                return bytes(1536)

        class Encoder:
            def encode(self, texts):
                return [Vector() for _ in texts]

        index = SemanticIndex(self.ledger, Encoder())
        self.assertEqual(index.update(), 1)
        self.assertEqual(index.update(), 0)
        index._matrix = ((self.ref,), object())
        self.assertTrue(self.store.delete_memory(OWNER, self.ref))
        self.assertEqual(index.update(), 0)
        self.assertIsNone(index._matrix)
        with self.store.transaction() as db:
            self.assertFalse(db.execute("SELECT * FROM recall_vectors").fetchall())

    async def test_semantic_expansion_and_erasure_without_model_files(self):
        self.service.encoder = SimpleNamespace(disabled=False, nearest=lambda q: {self.ref: .85})
        msg = question("Une montagne qui crache de la lave ?")
        hints = await self.service.context_for(msg)
        self.assertIn("basaltique", hints)
        self.store.delete_memory(OWNER, self.ref)
        self.assertNotIn("basaltique", await self.service.context_for(msg))
        self.service.encoder = None
