import asyncio
import json
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.phone_position import PhonePosition
from src.jade_runtime.runtime_actions import RuntimeActions


class PhonePositionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.now = 1800000000
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        store = MemoryStore(Path(self.temp.name).resolve() / "mobile.sqlite3")
        store.enable(("microphone", "goldaj"))
        self.actions = RuntimeActions(store, clock=lambda: self.now)
        self.phone = self.actions.phone
        self.thread = "mobile_thread_1"
        self.owner = Incoming("mobile", "Goldaj", "Où est mon téléphone ?", channel=self.thread)
        self.args = json.dumps({"operation": "phone_position", "value": "", "target": "", "offset": 0})

    async def pending(self):
        task = asyncio.create_task(self.actions.for_turn(self.owner)(self.args))
        await asyncio.sleep(0)
        ticket = self.phone.heartbeat(self.thread)
        self.assertIsNotNone(ticket)
        return task, ticket["id"]

    async def test_exact_fresh_position_is_on_demand_and_isolated_from_other_tabs(self):
        self.assertIsNone(self.phone.heartbeat(self.thread))
        task, ticket = await self.pending()
        self.assertIsNone(self.phone.heartbeat("another_device"))
        reading = {"id": ticket, "status": "ok", "latitude": 0.00012345, "longitude": -0.0123456,
                   "timestamp_ms": (self.now - 4) * 1000, "accuracy_m": 5.5}
        self.assertFalse(self.phone.report("another_device", reading))
        for bad in ({"latitude": True}, {"longitude": 181}, {"accuracy_m": float("nan")}):
            with self.assertRaises(ValueError):
                self.phone.report(self.thread, {**reading, **bad})
        self.assertTrue(self.phone.report(self.thread, reading))
        result = await task
        self.assertEqual(result["age_seconds"], 4)
        self.assertEqual(result["latitude"], reading["latitude"])
        self.assertFalse(result["approximate"])
        self.assertFalse(self.phone.report(self.thread, reading))
        self.assertIsNone(self.phone.heartbeat(self.thread))

    async def test_permission_loss_age_and_accuracy(self):
        for status in ("denied", "unavailable", "timeout"):
            task, ticket = await self.pending()
            self.phone.report(self.thread, {"id": ticket, "status": status})
            self.assertEqual(await task, {"status": status})
        for age in (-60, 300, 10):
            task, ticket = await self.pending()
            self.phone.report(self.thread, {"id": ticket, "status": "ok", "latitude": 0, "longitude": 0,
                                            "timestamp_ms": (self.now - age) * 1000, "accuracy_m": 1250})
            result = await task
            if age == 10:
                self.assertTrue(result["approximate"])
            else:
                self.assertEqual(result, {"status": "stale"})

    async def test_abandoned_or_unanswered_requests_do_not_survive_the_turn(self):
        task, ticket = await self.pending()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertFalse(self.phone.report(self.thread, {"id": ticket, "status": "timeout"}))
        offline = PhonePosition(timeout=.01)
        self.assertEqual((await offline.consult(self.owner, lambda: True))["status"], "téléphone_indisponible")
        self.assertIsNone(offline.heartbeat(self.thread))

    async def test_a_shared_channel_gets_the_receipt_only(self):
        source = Incoming("discord_voice", "Alice", "Montre-moi où je suis", speaker_id=12, account_id="12")
        self.assertEqual((await self.actions.for_turn(source)(self.args))["status"], "refusé")
        self.phone.heartbeat(self.thread)
        task = asyncio.create_task(self.phone.consult(source, lambda: True))
        await asyncio.sleep(0)
        ticket = self.phone.heartbeat(self.thread)
        self.assertTrue(ticket["display_only"])
        with self.assertRaises(ValueError):
            self.phone.report(self.thread, {"status": "displayed", "latitude": 0, "id": ticket["id"]})
        self.phone.report(self.thread, {"status": "displayed", "id": ticket["id"]})
        self.assertEqual(await task, {"status": "affiché_sur_le_téléphone", "emplacement": "Config"})
        self.phone.heartbeat("mobile_thread_2")
        self.assertEqual((await self.phone.consult(source, lambda: True))["status"], "plusieurs_appareils")
