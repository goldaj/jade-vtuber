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

    async def test_daily_schedule_advances_without_replaying_missed_occurrences(self):
        engine = await self.start()
        self.assertIn("Brouillon", engine.command(owner("proposer bilan read " + self.when() + " quotidien")))
        self.assertIn("récurrence UTC", engine.command(owner("activer bilan 1")))
        due = self.now + 30
        self.now = due
        engine.notify()
        await self.until(lambda: bool(self.missions()) and self.missions()[0]["state"] == "succeeded")
        row = self.schedules()[0]
        self.assertEqual((row["state"], row["last_state"], row["due"]), ("armed", "queued", due + 86400))
        self.assertEqual(len(self.calls), 1)
        await engine.close()
        self.now = due + 86400 * 3 + 10
        engine = await self.start()
        row = self.schedules()[0]
        self.assertEqual((row["state"], row["last_state"], row["due"]), ("armed", "missed", due + 86400 * 4))
        self.assertEqual(row["reason"], "offline_restart")
        self.assertEqual(len(self.calls), 1)
        self.now = row["due"]
        engine.notify()
        await self.until(lambda: len(self.missions()) == 2 and len(self.calls) == 2)
        engine.command(owner("pause bilan"))
        self.assertEqual(self.schedules()[0]["state"], "revoked")

    async def test_event_requires_confirmation_and_native_success_no_cascade(self):
        engine = await self.start()
        def events():
            with self.store.transaction() as db:
                return [dict(r) for r in db.execute("SELECT * FROM jade_routine_events")]
        self.assertIn("Brouillon", engine.command(owner("proposer bilan read diagnostic_reussi")))
        self.assertEqual(events()[0]["state"], "draft")
        engine.command(Incoming("mobile", "Goldaj", "!jade-mission lancer diagnostic", force_reply=True))
        await self.until(lambda: len(self.calls) == 1 and self.missions()[0]["state"] == "succeeded")
        self.assertEqual(len(self.missions()), 1)
        self.assertIn("événement", engine.command(owner("activer bilan 1")))
        self.now += 1
        engine.command(Incoming("mobile", "Goldaj", "!jade-mission lancer diagnostic", force_reply=True))
        await self.until(lambda: len(self.missions()) == 3 and len(self.calls) == 3
                         and all(r["state"] == "succeeded" for r in self.missions()))
        self.assertEqual(events()[0]["last_state"], "queued")
        self.now += 1
        engine.command(Incoming("mobile", "Goldaj", "!jade-mission lancer diagnostic", force_reply=True))
        await self.until(lambda: len(self.calls) == 4 and len(self.missions()) == 4)
        await asyncio.sleep(.02)
        self.assertEqual(len(self.missions()), 4)
        engine.command(owner("pause bilan"))
        self.assertEqual(events()[0]["state"], "revoked")

