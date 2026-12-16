"""Owner recipe findings: source-independent runtime authority and cognitive awareness."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from src.jade_runtime.cognitive_feedback import parse_feedback
from src.jade_runtime.cognitive_identity import CognitiveIdentity
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.runtime_actions import RuntimeActions, HotSetting, RUNTIME_PROMPT
from src.jade_runtime.reminders import ReminderService

OWNER = ("microphone", "goldaj")
DISCORD = ("discord", "123456789012345")
TWITCH = ("twitch", "23456789")


class AwarenessTests(unittest.IsolatedAsyncioTestCase):
    async def test_owner_tools_follow_verified_identity_not_channel(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = MemoryStore(Path(tmp) / "memory.sqlite3")
            store.enable(OWNER)
            for key in (DISCORD, TWITCH):
                store.enable(key)
                self.assertTrue(store.complete_link(key, store.begin_link(OWNER, target=key)))
            identity = CognitiveIdentity(store, "Jade.")
            source = Mock()
            source.query.return_value = {"status": "ok", "revision": "fixture"}
            actions = RuntimeActions(store, source=source, health=lambda: {"fixture": True},
                                     identity=identity)
            value = [0.3]
            actions.register_setting(HotSetting("dialogue.reply_probability", 0, 1,
                lambda: value[0], lambda x: value.__setitem__(0, x)))

            async def call(incoming, operation, target="", value=""):
                return await actions.for_turn(incoming)(json.dumps({
                    "operation": operation, "target": target, "value": value, "offset": 0}))

            from dataclasses import replace
            voice = Incoming("discord_voice", "Goldaj", "test",
                             channel="123456789012345", speaker_id=int(DISCORD[1]),
                             voice_session_id="a" * 32)
            sources = (
                Incoming("mobile", "Goldaj", "test"),
                Incoming("microphone", "Goldaj", "test"),
                Incoming("discord", "Goldaj", "test", account_id=DISCORD[1], channel=DISCORD[1]),
                Incoming("discord", "Goldaj", "test", account_id=DISCORD[1], channel=DISCORD[1], private_channel=True),
                voice,
                Incoming("twitch", "Goldaj", "test", account_id=TWITCH[1]),
            )
            reminders = ReminderService(Path(tmp) / "reminders.sqlite3", memory_store=store)
            for incoming in sources:
                self.assertIn("propriétaire vérifié", actions.note(incoming))
                self.assertIn("Apprentissage supervisé", actions.note(incoming))
                for op in ("runtime_health", "source_list", "source_search", "project_search",
                           "project_changes", "cognitive_state", "settings"):
                    self.assertEqual((await call(incoming, op))["status"], "ok", (incoming.platform, op))
                self.assertIsNotNone(await reminders.for_turn(incoming), incoming.platform)
            other = replace(voice, speaker_id=99)
            self.assertEqual((await call(other, "runtime_health"))["status"], "ok")
            catalog = await call(other, "capabilities")
            self.assertTrue(next(a for a in catalog["actions"] if a["id"] == "runtime_health")["authorized"])
            self.assertFalse(next(a for a in catalog["actions"] if a["id"] == "propose_setting")["authorized"])
            self.assertIsNone(await reminders.for_turn(other))
            proposal = await call(voice, "propose_setting", "dialogue.reply_probability", "0.5")
            command = "!jade-action confirmer " + proposal["code"]
            self.assertIn("inconnue", actions.command(replace(voice, text=command, voice_session_id="b" * 32)))
            self.assertIn("refusée", actions.command(replace(other, text=command)))
            self.assertIn("appliqué", actions.command(replace(voice, text=command)))
            self.assertEqual(value[0], 0.5)
            self.assertTrue(store.unlink(DISCORD))
            self.assertEqual((await call(voice, "source_list"))["status"], "ok")
            self.assertEqual((await call(voice, "propose_setting", "dialogue.reply_probability", "0.8"))["status"], "refusé")

    async def test_rules_and_autonomous_traits_observable_after_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.sqlite3"
            store = MemoryStore(path)
            store.enable(OWNER)
            identity = CognitiveIdentity(store, "Jade.")
            incoming = Incoming("mobile", "Goldaj", "Jade, désormais, sois plus concise.", message_id="one")
            result, _ = identity.feedback(incoming)
            self.assertTrue(result.changed)
            self.assertIsNone(parse_feedback("Jade, sois plus concise."))
            store.put_requested_ordinary(OWNER, scope="person", summary="Jade aime le thé.")
            self.assertFalse(identity.snapshot().traits)
            store.put_self_core(OWNER, summary="Jade aime le thé.", message_id="trait1")
            expected = identity.snapshot().version
            store = MemoryStore(path)
            identity = CognitiveIdentity(store, "Jade.")
            actions = RuntimeActions(store, identity=identity)
            result = await actions.for_turn(Incoming("microphone", "Goldaj", "test"))(
                json.dumps({"operation": "cognitive_state", "target": "", "value": "", "offset": 0}))
            self.assertEqual(result["revision"], expected)
            self.assertEqual(result["rules"], [{"key": "concision", "scope": "global", "value": "courte"}])
            self.assertEqual(result["traits"][0]["summary"], "Jade aime le thé.")
            self.assertNotIn("prompt", result)
            self.assertIn("runtime_health", RUNTIME_PROMPT)
            self.assertIn("cognitive_state", RUNTIME_PROMPT)
