import json
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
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

    async def call(self, operation, *, source=None, value="", target="dialogue.reply_probability"):
        return await self.service.for_turn(source or self.owner)(json.dumps({
            "operation": operation, "target": target, "value": value, "offset": 0}))

    def command(self, code, *, channel="private"):
        return self.service.command(Incoming("mobile", "Goldaj", "!jade-action confirmer " + code,
                                             channel=channel))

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
        self.assertEqual((await self.call("action_history", source=self.other))["status"], "refusé")
        self.assertIn("déjà", self.command(proposal["code"]))
        self.value = .3
        self.service = RuntimeActions(self.store, clock=lambda: self.clock)
        self.service.register_setting(self.binding)
        self.assertEqual(self.value, .5)
        rollback = await self.call("propose_rollback")
        self.assertIn("appliqué", self.command(rollback["code"]))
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

    def test_source_allowlist(self):
        self.assertTrue(allowed_path("src/jade_runtime/dialogue.py"))
        for path in ("../main.py", "src/jade_runtime/../main.py", "src/jade_runtime/.env",
                     "src/jade_runtime/private_backup.py", "C:/main.py", "docs/history/notes.md"):
            self.assertFalse(allowed_path(path), path)
