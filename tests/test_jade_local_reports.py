"""Manual read-only jobs. No scheduler, live account, paid model or external Git."""
import asyncio
from dataclasses import replace
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from src.jade_runtime.local_reports import LocalReports
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.mission_engine import MissionEngine
from src.jade_runtime.runtime_actions import RuntimeActions


class LocalReportsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = MemoryStore(Path(directory.name).resolve() / "reports.sqlite3")
        self.store.enable(("microphone", "goldaj"))
        self.runtime = SimpleNamespace(queue=asyncio.Queue(), concurrency_status=lambda: {"active": 0})
        self.source = SimpleNamespace(inventory_summary=Mock(return_value={"revision": "fixture"}))
        self.actions = RuntimeActions(self.store, source=self.source)
        self.owner = Incoming("mobile", "Goldaj", "Fais ton bilan", channel="private", message_id="one")
        self.attach()

    def attach(self):
        self.reports = self.actions.reports = LocalReports(self.runtime, self.actions)
        self.addAsyncCleanup(self.reports.close)

    async def call(self, operation, target="", value="", actor=None):
        return await self.actions.for_turn(actor or self.owner)(json.dumps(
            {"operation": operation, "target": target, "value": value, "offset": 0}))

    async def finish(self, answer):
        identifier = answer.get("id") or answer["mission"]["id"]
        task = self.reports._jobs.get(identifier)
        if task:
            await asyncio.wait_for(task, 5)
        return await self.call("report_read", identifier)

    async def test_report_versions_memory_and_git_once_with_no_scheduler(self):
        self.assertIn("report_run", self.actions.note(self.owner).catalog())
        self.assertIn("bilan_local", self.actions.note(self.owner, guide="bilans"))
        self.assertIsNone(self.reports._engine)
        with patch.object(MissionEngine, "_admit_scheduled", side_effect=AssertionError), \
             patch.object(MissionEngine, "_diagnostic_event", side_effect=AssertionError):
            result = await self.finish(await self.call("report_run", "bilan_local"))
            self.assertEqual(result["mission"]["state"], "succeeded", result)
            self.assertEqual(result["mission"]["reserved_cost"], 0)
            self.assertEqual(result["mission"]["reserved_calls"], 0)
            self.assertEqual(result["checkpoints"][0]["result"]["n1"]["stored"], 0)
            self.assertEqual(result["checkpoints"][1]["result"]["revision"], "fixture")
            replay = await self.call("report_run", "bilan_local")
            self.assertEqual(replay["status"], "duplicate")
            self.source.inventory_summary.assert_called_once_with()
            result = await self.finish(await self.call("report_run", "diagnostic"))
            self.assertEqual(result["mission"]["state"], "succeeded", result)
            self.assertEqual(len(result["checkpoints"]), 3)
            self.assertIsNone(self.reports._engine.worker)
            self.assertFalse(self.reports._jobs)
        await self.reports.close()
        self.attach()
        self.assertEqual(len((await self.call("report_read"))["reports"]), 2)

    async def test_wait_pause_resume_and_cancel_while_discussion_has_priority(self):
        self.runtime.queue.put_nowait(1)
        queued = await self.call("report_run", "bilan_local")
        self.assertEqual(queued["status"], "queued")
        identifier = queued["id"]
        self.assertEqual((await self.call("report_run", identifier, "pause"))["state"], "paused")
        self.source.inventory_summary.assert_not_called()
        self.runtime.queue.get_nowait()
        self.runtime.queue.task_done()
        resumed = await self.finish(await self.call("report_run", identifier, "resume"))
        self.assertEqual(resumed["mission"]["state"], "succeeded")
        self.runtime.queue.put_nowait(2)
        pending = await self.call("report_run", "diagnostic")
        self.assertEqual((await self.call("report_run", pending["id"], "cancel"))["state"], "cancelled")
        self.runtime.queue.get_nowait()
        self.runtime.queue.task_done()
        self.assertFalse((await self.finish(pending))["checkpoints"])

    async def test_restart_requires_explicit_resume_and_ignores_non_reports(self):
        self.runtime.queue.put_nowait(1)
        identifier = (await self.call("report_run", "bilan_local"))["id"]
        await self.reports.close()
        with self.store.transaction() as db:
            db.execute("UPDATE jade_missions SET state='running' WHERE id=?", (identifier,))
        self.runtime.queue.get_nowait()
        self.runtime.queue.task_done()
        self.attach()
        self.assertEqual((await self.call("report_read", identifier))["mission"]["state"], "paused")
        self.source.inventory_summary.assert_not_called()
        with self.store.transaction() as db:
            db.execute("UPDATE jade_missions SET plan='diagnostic',state='queued' WHERE id=?", (identifier,))
        self.assertEqual((await self.call("report_read", identifier))["status"], "indisponible")
        self.assertEqual((await self.call("report_read"))["reports"], [])
        self.assertIsNone(self.reports._engine._claim(report_id=identifier))

    async def test_pause_deadline_is_visible_even_without_a_scheduler(self):
        self.runtime.queue.put_nowait(1)
        identifier = (await self.call("report_run", "bilan_local"))["id"]
        await self.call("report_run", identifier, "pause")
        with self.store.transaction() as db:
            db.execute("UPDATE jade_missions SET deadline=0 WHERE id=?", (identifier,))
        row = (await self.call("report_read", identifier))["mission"]
        self.assertEqual((row["state"], row["reason"]), ("failed", "deadline"))
        self.assertEqual((await self.call("report_run", identifier, "resume"))["status"], "refusé")
        self.source.inventory_summary.assert_not_called()

    async def test_no_custom_plan_system_initiative_or_unverified_request(self):
        other = Incoming("discord", "Goldaj", "Diagnostic", account_id="42", private_channel=True)
        for actor in (other, replace(self.owner, system_initiative=True)):
            self.assertEqual((await self.call("report_run", "diagnostic", actor=actor))["status"], "refusé")
        self.assertIsNone(self.reports._engine)
        self.assertEqual((await self.call("report_run", "routine.old"))["status"], "refusé")
        self.assertEqual((await self.call("report_read"))["reports"], [])
