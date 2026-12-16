import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

from src.jade_runtime.intent_engine import INTENT_DISPLAY_NAMES
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.responses_chat import ResponsesChat
from src.jade_runtime.runtime_actions import Capability, HotSetting, RuntimeActions
from src.jade_runtime.source_index import allowed_path


class RuntimeActionsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = MemoryStore(Path(self.tmp.name).resolve() / "memory.sqlite3")
        self.store.enable(("microphone", "goldaj"))
        self.value = 0.3
        self.clock = 1000
        self.service = RuntimeActions(self.store, clock=lambda: self.clock)
        self.binding = HotSetting("dialogue.reply_probability", 0, 1, lambda: self.value,
                                  lambda value: setattr(self, "value", value))
        self.service.register_setting(self.binding)
        self.owner = Incoming("mobile", "Goldaj", "réglage", channel="private", message_id="one")
        self.other = Incoming("discord", "Goldaj", "réglage", account_id="42", private_channel=True)

    async def test_occupations_survive_room_changes_and_time_offline_without_fake_progress(self):
        home = self.service.home
        self.assertIsNone(home.state())
        await self.service.room.report({"room": "bedroom"})
        self.clock += 75 + 120
        self.assertEqual(home.state()["activity"]["step"], 2)
        home.interact()
        self.assertIn("p. 2", self.service.note().catalog())
        self.clock += 60
        home.interact()
        await home.flush()
        self.assertEqual(home.state()["status"], "paused")
        self.clock += 75
        self.assertEqual(home.state()["activity"]["remaining_s"], 60)
        # A request without an on-screen confirmation never moves the bookmark.
        self.service.room.request("living")
        self.assertEqual(home.state()["room"], "bedroom")
        await self.service.room.report({"room": "living"})
        self.clock += 75 + 241
        restarted = RuntimeActions(self.store, clock=lambda: self.clock)
        self.assertEqual(restarted.home.state()["activity"]["kind"], "drawing")
        self.assertEqual(restarted.home.state()["activity"]["step"], 2)
        await restarted.room.report({"room": "kitchen"})
        self.clock += 76
        self.assertEqual(restarted.home.state()["activity"]["kind"], "tea")
        self.clock += 180
        self.assertEqual(restarted.home.state()["activity"]["kind"], "rest")
        await restarted.room.report({"room": "bedroom"})
        self.clock += 75
        self.assertEqual(restarted.home.state()["activity"]["remaining_s"], 60)
        self.clock += 60
        for platform in ("mobile", "discord_voice", "twitch", "console", "microphone", "local_http"):
            result = await restarted.for_turn(Incoming(platform, "Alice", "Ta page ?"))(
                json.dumps(dict(operation="body_state", target="", value="", offset=0)))
            self.assertEqual(result["home"]["activity"]["step"], 3)
            self.assertTrue(result["home"]["simulated"])

    async def call(self, operation, *, source=None, value="", target="dialogue.reply_probability"):
        return await self.service.for_turn(source or self.owner)(json.dumps({
            "operation": operation, "target": target, "value": value, "offset": 0}))

    def command(self, code, *, channel="private"):
        return self.service.command(Incoming("mobile", "Goldaj", "!jade-action confirmer " + code,
                                             channel=channel))

    async def test_predictions_compare_observed_results_without_rewriting_history(self):
        item = {"claim": "Encore 12 jours de soleil", "test": "12 relevés positifs",
                "horizon": "2032-03-26T17:00:00+02:00", "probability": 80, "sources": ["station locale"]}

        async def predict(author="goldaj", actor=None, **changes):
            return await self.call("prediction_add", target=author, source=actor,
                                   value=json.dumps(item | changes))

        self.assertIn("prediction_resolve", self.service.note(self.owner, guide="predictions"))
        self.assertEqual((await predict(actor=self.other))["status"], "refusé")
        for bad in ({"probability": 110}, {"probability": True}, {"test": ""},
                    {"horizon": "1970-01-01T00:00:15Z"}, {"horizon": "2030-01-01"},
                    {"sources": ["password = 'fixture-nonpubliable'"]}):
            self.assertEqual((await predict(**bad))["status"], "refusé", bad)
        entry = await predict()
        self.assertTrue(entry["changed"])
        self.assertFalse((await predict())["changed"])
        self.assertTrue((await predict("jade", probability=None))["changed"])
        identifier = entry["id"]

        async def judge(outcome):
            return await self.call("prediction_resolve", target=identifier, value=json.dumps(
                {"verdict": outcome, "reason": "État détaillé de la station", "sources": ["bulletin"]}))

        self.clock += 20
        self.assertTrue((await judge("undetermined"))["changed"])
        self.assertFalse((await judge("undetermined"))["changed"])
        self.clock += 20
        self.assertTrue((await judge("verified"))["changed"])
        self.service = RuntimeActions(self.store, clock=lambda: self.clock)
        detail = await self.call("prediction_list", target=identifier, source=self.other)
        self.assertEqual(detail["claim"], item["claim"])
        self.assertEqual(detail["horizon"], "2032-03-26T15:00:00+00:00")
        self.assertEqual([x["verdict"] for x in detail["reviews"]], ["verified","undetermined"])
        self.assertLess(detail["at"], detail["reviews"][-1]["at"])
        results = await self.call("prediction_list", target="soleil")
        goldaj, jade = results["by_author"]
        self.assertEqual((goldaj["scored"], goldaj["brier"]), (1, .04))
        self.assertEqual((jade["pending"], jade["brier"]), (1, None))
        self.assertTrue((await judge("refuted"))["changed"])
        results = await self.call("prediction_list", target="goldaj")
        self.assertEqual((results["by_author"][0]["refuted"], results["by_author"][0]["brier"]), (1, .64))

    async def test_room_choice_needs_a_renderer_and_replay_cannot_replace_a_manual_choice(self):
        for platform in ("console", "microphone", "mobile", "local_http", "discord", "discord_voice", "twitch"):
            incoming = Incoming(platform, "Alice", "Et si on allait là où tu prends le thé ?")
            result = await self.call("room_set", source=incoming, target="", value="living")
            self.assertEqual(result, {"status": "demandé", "room": "living"})
        action = self.service.for_turn(self.owner)
        request = json.dumps({"operation": "room_set", "target": "", "offset": 0, "value": "kitchen"})
        original = await action(request, call_id="abc")
        self.assertEqual(RuntimeActions(self.store).room.observation()["status"], "inconnu")
        previous = self.service.room.current()
        self.assertEqual((await self.service.room.report({"room": "bedroom"}))["status"], "accepted")
        self.assertEqual(await action(request, call_id="abc"), original)
        self.assertEqual((await self.service.room.report(previous))["status"], "ignored")
        self.assertEqual((await self.call("body_state"))["room"]["room"], "bedroom")
        self.assertEqual((await self.call("room_set", target="", value="terrace"))["status"], "refusé")
        self.assertEqual((await self.call("room_set", target="", value="living"))["status"], "demandé")
        self.clock += 15
        saved = RuntimeActions(self.store, clock=lambda: self.clock).room
        self.assertEqual(saved.observation(), {"room": "bedroom", "status": "mémorisé", "age_seconds": 15})
        self.assertEqual((await saved.report(saved.current()))["status"], "accepted")
        self.assertEqual(saved.observation()["status"], "rapporté")
        self.assertIn("room_set", self.service.note().catalog())

    async def test_hairstyle_command_is_cosmetic_only_on_every_transport(self):
        for platform in ("console", "microphone", "mobile", "local_http", "discord", "discord_voice", "twitch"):
            with self.subTest(platform=platform):
                incoming = Incoming(platform, "Interlocuteur", "Et si tu mettais ton carré fleuri ?")
                for style in ("floral-long-bob", "classic"):
                    result = await self.call("hairstyle_set", source=incoming, target="", value=style)
                    self.assertEqual(result, {"status": "demandé", "style": style})
                    self.assertEqual((await self.call("body_state", source=incoming))["hairstyle"], result)
        prior = self.service.hairstyle.current()
        for target, style in (("", "ParamJadeHairStyle"), ("somewhere/else", "floral-long-bob"), ("", "")):
            result = await self.call("hairstyle_set", target=target, value=style)
            self.assertEqual(result["status"], "refusé")
            self.assertEqual(self.service.hairstyle.current(), prior)

    async def test_explicit_hairstyle_request_refreshes_but_replay_leaves_newest_selection(self):
        request = json.dumps({
            "operation": "hairstyle_set", "target": "", "value": "floral-long-bob", "offset": 0,
        })
        action = self.service.for_turn(self.owner)
        first = await action(request, call_id="request")
        original = self.service.hairstyle.current()
        self.assertTrue(self.service.hairstyle.acknowledge(original["style"], original["revision"]))

        await self.service.for_turn(self.owner)(request, call_id="new-turn")
        later = self.service.hairstyle.current()
        self.assertNotEqual(later["revision"], original["revision"])
        self.assertEqual(self.service.hairstyle.observation()["status"], "demandé")

        manual = self.service.hairstyle.request("classic")
        self.assertEqual(await action(request, call_id="request"), first)
        self.assertEqual(self.service.hairstyle.current(), manual)

    async def test_trading_uses_the_same_read_tool_on_every_transport(self):
        view = {"assets": {"BTC": {"position": {"unrealized_pnl_usd": "123.45"}}}}
        report = SimpleNamespace(observation_age="12 min", for_asset=lambda target, *, history: view)
        read = AsyncMock(return_value=report)
        service = RuntimeActions(trading_reader=SimpleNamespace(read=read))
        request = json.dumps({"operation": "trading_status", "target": "BTC", "value": "", "offset": 0})

        for platform in ("console", "microphone", "mobile", "local_http", "discord", "discord_voice", "twitch"):
            with self.subTest(platform=platform):
                incoming = Incoming(platform, "Interlocuteur", "Quel est le PnL de BTC ?")
                self.assertIn("trading_status", service.note(incoming))
                action = service.for_turn(incoming)
                self.assertEqual(await action(request),
                                 {"status": "ok", "observation_age": "12 min", "trading": view})
                self.assertEqual((await action(request))["status"], "ok")
        self.assertEqual(read.await_count, 7)

    async def test_weather_read_keeps_actual_weather_and_reported_scenery_separate(self):
        displayed = {"status": "rapporté", "condition": "snow", "phase": "dawn", "mode": "synchronise"}
        current = {"status": "ready", "condition": "cloudy", "source": "open-meteo", "label": "Annecy"}
        reader = AsyncMock(return_value={"display": displayed, "weather": current})
        self.assertNotIn("weather_status", self.service.note(self.other))
        self.assertEqual(await self.call("weather_status", source=self.other, target=""), {"status": "indisponible"})
        self.service.register_world_weather_reader(reader)
        self.assertIn("de ta propre initiative", self.service.note(self.other))
        actions = (await self.call("capabilities", source=self.other))["actions"]
        weather = next(action for action in actions if action["id"] == "weather_status")
        self.assertTrue(weather["authorized"])
        self.assertEqual(weather["risk"], "read")
        reader.assert_not_awaited()

        for platform in ("console", "microphone", "mobile", "local_http", "discord", "discord_voice", "twitch"):
            with self.subTest(platform=platform):
                incoming = Incoming(platform, "Interlocuteur", "Il fait quel temps autour de toi ?")
                result = await self.call("weather_status", source=incoming, target="")
                self.assertEqual(result, {"status": "ok", "display": displayed, "weather": current})
                reader.assert_awaited_with("")

        result = await self.call("weather_status", source=self.other, target="  Annecy  ")
        self.assertEqual(result["weather"]["label"], "Annecy")
        reader.assert_awaited_with("Annecy")

    async def test_weather_read_rejects_non_read_arguments_and_handles_provider_failure(self):
        reader = AsyncMock(side_effect=TimeoutError)
        self.service.register_world_weather_reader(reader)
        self.assertEqual(await self.call("weather_status", target="", value="rain"), {"status": "refusé"})
        reader.assert_not_awaited()
        self.assertEqual(await self.call("weather_status", target="Annecy"), {"status": "indisponible"})

    async def test_confirmation_scope_replay_rollback_and_persistence(self):
        proposal = await self.call("propose_setting", value="0.5")
        self.assertEqual(proposal["status"], "confirmation_requise")
        self.assertEqual(self.value, .3)
        repeated = await self.call("propose_setting", value="0.5")
        self.assertEqual(repeated["code"], proposal["code"])
        self.assertIn("inconnue", self.command(proposal["code"], channel="other"))
        self.assertEqual(self.value, .3)
        self.assertIn("appliqué", self.command(proposal["code"]))
        self.assertEqual(self.value, .5)
        history = await self.call("action_history")
        self.assertEqual(history["items"][0]["state"], "applied")
        self.assertNotIn("code", history["items"][0])
        public_history = await self.call("action_history", source=self.other)
        self.assertEqual(public_history["status"], "ok")
        self.assertNotIn("code", public_history["items"][0])
        self.assertIn("déjà", self.command(proposal["code"]))
        self.value = .3
        self.service = RuntimeActions(self.store, clock=lambda: self.clock)
        self.service.register_setting(self.binding)
        self.assertEqual(self.value, .5)
        rollback = await self.call("propose_rollback")
        self.assertIn("appliqué", self.command(rollback["code"]))
        self.assertEqual(self.value, .3)

    async def test_failed_rollback_consumes_confirmation_across_restart(self):
        calls = []
        def broken_write(value):
            calls.append(value)
            raise RuntimeError("synthetic failed write")
        self.service = RuntimeActions(self.store, clock=lambda: self.clock)
        self.service.register_setting(HotSetting("dialogue.reply_probability", 0, 1,
                                                 lambda: self.value, broken_write))
        proposal = await self.call("propose_setting", value="0.5")
        self.assertIn("retour arrière non confirmé", self.command(proposal["code"]))
        self.assertEqual(calls, [.5, .3])
        self.assertEqual((await self.call("action_history"))["items"][0]["state"], "failed")
        self.service = RuntimeActions(self.store, clock=lambda: self.clock)
        self.service.register_setting(self.binding)
        self.assertIn("failed", self.command(proposal["code"]))
        self.assertEqual(self.value, .3)

    async def test_refusal_expiry_stale_and_revoke(self):
        self.assertEqual((await self.call("propose_setting", value="0.9", source=self.other))["status"], "refusé")
        for value in ("true", "1.1", "NaN", "\"0.9\""):
            self.assertEqual((await self.call("propose_setting", value=value))["status"], "refusé")
        p = await self.call("propose_setting", value="0.4")
        q = await self.call("propose_setting", value="0.5")
        self.command(p["code"])
        self.assertIn("état modifié", self.command(q["code"]))
        self.assertEqual(self.value, .4)
        p = await self.call("propose_setting", value="0.6")
        self.clock += 301
        self.assertIn("expired", self.command(p["code"]))
        p = await self.call("propose_setting", value="0.7")
        self.service.command(Incoming("mobile", "Goldaj", "!jade-action annuler-tout", channel="private"))
        self.assertIn("cancelled", self.command(p["code"]))
        self.assertEqual(self.value, .4)

    async def test_capability_is_live_and_unknown_is_not_success(self):
        self.service.register_capability(Capability("test", "test", lambda: "raccordé" if self.value > .4 else "indisponible"))
        first = await self.call("capabilities", source=self.other)
        self.assertEqual(first["capabilities"][0]["status"], "indisponible")
        self.value = .7
        self.assertEqual((await self.call("capabilities"))["capabilities"][0]["status"], "raccordé")
        self.assertIsNone(self.service.command(Incoming("mobile", "Goldaj", "exemple: !jade-action confirmer 12345678")))

    async def test_capabilities_tool_returns_configured_expressions_without_a_renderer(self):
        response = {"output": [{"type": "function_call", "name": "jade_runtime_action",
                                "call_id": "catalog", "arguments": json.dumps({
                                    "operation": "capabilities", "target": "", "value": "", "offset": 0})}]}
        actions = SimpleNamespace(runtime_action=self.service.for_turn(self.other))
        output, = await ResponsesChat(None, None)._prepare_tool_outputs(response, actions)
        self.assertEqual((output["type"], output["call_id"]), ("function_call_output", "catalog"))
        catalog = json.loads(output["output"])["intent_catalog"]
        self.assertEqual(catalog["display_names_fr"], dict(INTENT_DISPLAY_NAMES))
        self.assertEqual(catalog["display_names_fr"]["surprised"], "surprise")
        self.assertEqual(catalog["mobile_r21_variants"], ["A", "B"])
        self.assertEqual((await self.call("body_state", source=self.other))["status"], "inconnu")

    async def test_supervision_is_public_local_and_content_free(self):
        from src.jade_runtime.dialogue import Dialogue
        from src.jade_runtime.orchestrator import Runtime
        from unittest.mock import Mock, AsyncMock

        runtime = Runtime(Dialogue(AsyncMock(), "Jade"), AsyncMock())
        now = runtime.metrics.clock()
        for turn, platform in ((1, "discord"), (2, "private-fixture-channel")):
            runtime.metrics.begin(turn, platform, "text", now)
            runtime.metrics.mark(turn, "llm_start")
            runtime.metrics.mark(turn, "llm_end")
            runtime.metrics.add_tokens(turn, input_tokens=12, output_tokens=3)
            runtime.metrics.end(turn)
        probe = Mock(side_effect=runtime.supervision_status)
        self.service = RuntimeActions(self.store, health=probe)
        result = await self.call("runtime_health", source=self.other)
        self.assertEqual(result["status"], "ok")
        probe.assert_called_once()
        result = await self.call("runtime_health")
        self.assertEqual(result["status"], "ok")
        report = result["health"]
        self.assertEqual([x["platform"] for x in report["groups"]], ["discord"])
        self.assertEqual(report["groups"][0]["usage"]["input_tokens"], 12)
        self.assertIsNone(report["first_audible_ms"])
        self.assertIsNone(report["cost_usd"])
        self.assertNotIn("private-fixture-channel", json.dumps(report))
        self.assertEqual(report["concurrency"]["queued"], 0)
        self.assertEqual(probe.call_count, 2)
        unavailable = RuntimeActions(self.store)
        self.service = unavailable
        self.assertEqual((await self.call("runtime_health"))["status"], "indisponible")

    async def test_automation_status_never_executes_and_rechecks_revoked_owner(self):
        from unittest.mock import Mock
        reader = Mock(return_value={"status": "ok", "missions": []})
        self.assertEqual((await self.call("automation_status", target=""))["status"], "indisponible")
        self.service.register_automation_reader(reader)
        self.assertEqual((await self.call("automation_status", source=self.other, target=""))["status"], "refusé")
        reader.assert_not_called()
        self.assertEqual((await self.call("automation_status", value="1", target=""))["status"], "refusé")
        reader.assert_not_called()
        self.assertEqual((await self.call("automation_status", target=""))["status"], "ok")
        reader.assert_called_once_with(self.owner, "", 0)
        self.assertEqual(self.value, .3)

    def test_source_allowlist(self):
        self.assertTrue(allowed_path("src/jade_runtime/dialogue.py"))
        for path in ("../main.py", "src/jade_runtime/../main.py", "src/jade_runtime/.env",
                     "src/jade_runtime/private_backup.py", "C:/main.py", "docs/history/notes.md"):
            self.assertFalse(allowed_path(path), path)
