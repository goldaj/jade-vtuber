"""DEV-073 calendar: one-shot admission, no catch-up or implicit authority."""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.action_contracts import MissionLimits
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.mission_engine import MissionEngine, MissionPlan, MissionStep


def owner(raw):
    return Incoming("mobile", "Goldaj", "!jade-routine " + raw,
                    channel="private", force_reply=True)


class CalendarTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.store = MemoryStore(Path(root.name).resolve() / "memory.sqlite3")
        self.store.enable(("microphone", "goldaj"))
        self.now = 1800000000
        self.calls = []
        self.allowed = True
        async def run(context):
            self.calls.append(context.operation_id)
            return {"ok": True}
        self.plan = MissionPlan("diagnostic", 1, (MissionStep("read", run),),
                                MissionLimits(8, 120, 0, 0))

    async def start(self):
        engine = MissionEngine(self.store, (self.plan,), clock=lambda: self.now,
                               can_start=lambda: self.allowed)
        await engine.start()
        self.addAsyncCleanup(engine.close)
        return engine

    def when(self, seconds=30):
        return datetime.fromtimestamp(self.now + seconds, timezone.utc).isoformat(timespec="seconds")

    def schedules(self):
        with self.store.transaction() as db:
            return [dict(r) for r in db.execute("SELECT * FROM jade_routine_schedules")]

    def missions(self):
        with self.store.transaction() as db:
            return [dict(r) for r in db.execute("SELECT * FROM jade_missions")]

    async def until(self, condition):
        async with asyncio.timeout(2):
            while not condition():
                await asyncio.sleep(.005)

    async def test_confirmation_idempotent_priority_and_real_result(self):
        engine = await self.start()
        due = self.when()
        self.assertIn("refusée", engine.command(owner("proposer bilan read 2027-01-01T10:00:00")))
        self.assertIn("Simulation", engine.command(owner("simuler bilan read " + due)))
        self.assertEqual(self.schedules(), [])
        self.assertIn("Brouillon", engine.command(owner("proposer bilan read " + due)))
        self.assertEqual(self.schedules()[0]["state"], "draft")
        self.assertIn("refusée", engine.command(owner("activer bilan 2")))
        self.assertIn("lancement unique", engine.command(owner("activer bilan 1")))
        self.assertIn("armed", engine.command(owner("liste")))
        self.assertEqual(self.missions(), [])
        self.allowed = False
        self.now += 30
        engine.notify()
        await self.until(lambda: bool(self.missions()))
        self.assertEqual(self.missions()[0]["state"], "queued")
        self.assertEqual(self.schedules()[0]["state"], "queued")
        self.assertEqual(self.calls, [])
        self.allowed = True
        engine.notify()
        await self.until(lambda: self.missions()[0]["state"] == "succeeded")
        for _ in range(3):
            engine.notify()
            await asyncio.sleep(.005)
        self.assertEqual(len(self.missions()), 1)
        self.assertEqual(len(self.calls), 1)

    async def test_restart_misses_due_without_replaying(self):
        engine = await self.start()
        engine.command(owner("proposer bilan read " + self.when()))
        engine.command(owner("activer bilan 1"))
        await engine.close()
        self.now += 31
        engine = await self.start()
        engine.notify()
        await asyncio.sleep(.02)
        self.assertEqual(self.schedules()[0]["state"], "missed")
        self.assertEqual(self.schedules()[0]["reason"], "offline_restart")
        self.assertEqual(self.missions(), [])
        self.assertEqual(self.calls, [])

    async def test_pause_revokes_calendar_and_draft_never_runs(self):
        engine = await self.start()
        engine.command(owner("proposer bilan read " + self.when()))
        engine.command(owner("activer bilan 1"))
        engine.command(owner("pause bilan"))
        engine.command(owner("proposer autre read " + self.when()))
        self.now += 30
        engine.notify()
        await asyncio.sleep(.02)
        states = {row["name"]: row["state"] for row in self.schedules()}
        self.assertEqual(states, {"bilan": "revoked", "autre": "draft"})
        self.assertIn("refusée", engine.command(owner("activer autre 1")))
        self.assertEqual(self.missions(), [])

    async def test_overlapping_manual_mission_is_not_duplicated(self):
        engine = await self.start()
        engine.command(owner("proposer bilan read " + self.when()))
        engine.command(owner("activer bilan 1"))
        self.allowed = False
        engine.command(owner("lancer bilan"))
        self.now += 30
        engine.notify()
        await self.until(lambda: self.schedules()[0]["state"] == "skipped")
        self.assertEqual(self.schedules()[0]["reason"], "overlap")
        self.assertEqual(len(self.missions()), 1)
        self.assertEqual(self.calls, [])
