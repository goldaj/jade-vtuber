"""Offline: real private SQLite fixture and trusted simulated plans."""
import asyncio
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.action_contracts import MissionLimits
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.mission_engine import MissionEngine, MissionPlan, MissionStep


def owner(text, message_id=""):
    # Match MobileGateway: a private mobile turn always requests a reply.
    return Incoming("mobile", "Goldaj", text, channel="private",
                    message_id=message_id, force_reply=True)


class MissionEngineTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = MemoryStore(Path(self.tmp.name).resolve() / "memory.sqlite3")
        self.store.enable(("microphone", "goldaj"))

    def rows(self):
        with self.store.transaction() as db:
            return [dict(row) for row in db.execute("SELECT * FROM jade_missions ORDER BY created,id")]

    async def state(self, expected, *, identifier=None):
        async with asyncio.timeout(2):
            while True:
                rows = self.rows()
                matches = [r for r in rows if identifier is None or r["id"] == identifier]
                if matches and matches[-1]["state"] == expected:
                    return matches[-1]
                await asyncio.sleep(.005)

    async def build(self, steps, *, can_start=lambda: True, limits=None):
        plan = MissionPlan("diagnostic", 1, tuple(steps), limits or MissionLimits(8, 120, 0, 0))
        engine = MissionEngine(self.store, (plan,), can_start=can_start)
        await engine.start()
        self.addAsyncCleanup(engine.close)
        return engine

    async def test_authority_priority_and_replay_of_same_admission(self):
        allowed = False
        calls = []
        async def run(context):
            calls.append(context.operation_id)
            return {"ok": True}
        engine = await self.build([MissionStep("read", run)], can_start=lambda: allowed)
        self.assertIn("refusée", engine.command(Incoming(
            "discord", "Goldaj", "!jade-mission lancer diagnostic", account_id="42", private_channel=True)))
        self.assertEqual(self.rows(), [])
        request = owner("!jade-mission lancer diagnostic", "once")
        self.assertIn("enregistrée", engine.command(request))
        row = await self.state("queued")
        self.assertIn("déjà", engine.command(request))
        await asyncio.sleep(.02)
        self.assertEqual(calls, [])
        allowed = True
        engine.notify()
        await self.state("succeeded", identifier=row["id"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(len(self.rows()), 1)
        self.assertIn("1 étapes confirmées", engine.command(owner("!jade-mission état " + row["id"])))

    async def test_automation_observations_only_confirm_committed_checkpoints(self):
        from src.jade_runtime.runtime_actions import RuntimeActions
        import json
        allowed = False
        async def run(context):
            return {"local_report": True}
        engine = await self.build([MissionStep("read", run)], can_start=lambda: allowed)
        actions = RuntimeActions(self.store)
        actions.register_automation_reader(engine.observations)
        engine.command(owner("!jade-routine proposer bilan read"))
        engine.command(owner("!jade-routine activer bilan 1"))
        engine.command(owner("!jade-routine lancer bilan"))
        mission = await self.state("queued")
        async def observe(source, target=""):
            return await actions.for_turn(source)(json.dumps({"operation": "automation_status",
                "target": target, "value": "", "offset": 0}))
        result = await observe(owner("Mes automatismes"))
        self.assertEqual(result["missions"][0]["state"], "queued")
        self.assertEqual(result["routines"][0]["state"], "active")
        details = await observe(owner("Résultat ?"), mission["id"])
        self.assertEqual(details["checkpoints"], [])
        self.assertNotIn("owner_person", str(details))
        self.assertNotIn("request_key", str(details))
        self.assertEqual((await observe(Incoming("discord", "Goldaj", "Résultat ?",
            account_id="42", private_channel=True), mission["id"]))["status"], "refusé")
        allowed = True
        engine.notify()
        await self.state("succeeded", identifier=mission["id"])
        details = await observe(owner("Résultat ?"), mission["id"])
        self.assertEqual(details["mission"]["state"], "succeeded")
        self.assertEqual(details["checkpoints"][0]["result"], {"local_report": True})
        self.assertEqual(len(self.rows()), 1)

    async def test_local_inventory_is_real_read_only_report(self):
        import subprocess
        import shutil
        from src.jade_runtime.mission_engine import local_inventory_plan
        from src.jade_runtime.source_index import SourceIndex
        if not shutil.which("git"):
            self.skipTest("Git required for synthetic source fixture")
        repo = Path(self.tmp.name).resolve() / "repo"
        repo.mkdir()
        (repo / "src/jade_runtime").mkdir(parents=True)
        (repo / "src/jade_runtime/runtime.py").write_text("print('synthetic')", encoding="utf-8")
        (repo / "src/jade_runtime/private.py").write_text("secret = 'do-not-return'", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "-c", "user.email=fixture@example.invalid",
                        "-c", "user.name=Fixture", "commit", "-qm", "synthetic"], check=True)
        key = ("microphone", "goldaj")
        self.store.put(key, kind="ordinary", scope="person", summary="Synthetic private fact")
        self.store.append_conversation_turn(key, "person", source_platform="mobile",
                    message_id="fixture", user_content="Synthetic private question", assistant_content="Synthetic reply")
        engine = MissionEngine(self.store, (local_inventory_plan(self.store, SourceIndex(repo)),))
        await engine.start()
        self.addAsyncCleanup(engine.close)
        self.assertIn("enregistrée", engine.command(owner("!jade-mission lancer bilan_local")))
        row = await self.state("succeeded")
        result = engine.observations(owner("bilan"), row["id"])
        checkpoints = result["checkpoints"]
        self.assertEqual(len(checkpoints), 2)
        memory, code = (item["result"] for item in checkpoints)
        self.assertEqual(memory["n1"]["retained"], 1)
        self.assertEqual(memory["n2"]["retained"], 1)
        self.assertEqual(code["python_files"], 1)
        self.assertNotIn("Synthetic private", str(result))
        self.assertNotIn("do-not-return", str(result))
        self.assertEqual(row["reserved_calls"], 0)
        self.assertEqual(row["reserved_cost"], 0)
        self.assertEqual(self.store.search_global(query="Synthetic private fact", level="2")["items"][0]["summary"],
                         "Synthetic private fact")

    async def test_pause_resume_reuses_safe_step_id_and_checkpoints(self):
        started = asyncio.Event()
        release = asyncio.Event()
        first_calls, second_calls = [], []
        async def first(context):
            first_calls.append(context.operation_id)
            return {"first": True}
        async def second(context):
            second_calls.append(context.operation_id)
            started.set()
            await release.wait()
            return {"second": True}
        engine = await self.build([MissionStep("first", first), MissionStep("second", second)])
        engine.command(owner("!jade-mission lancer diagnostic"))
        await asyncio.wait_for(started.wait(), 2)
        row = self.rows()[0]
        self.assertEqual(row["next_step"], 1)
        self.assertIn("Arrêt demandé", engine.command(owner("!jade-mission pause " + row["id"])))
        await self.state("paused")
        release.set()
        engine.command(owner("!jade-mission reprendre " + row["id"]))
        await self.state("succeeded")
        self.assertEqual(len(first_calls), 1)
        self.assertEqual(len(second_calls), 2)
        self.assertEqual(second_calls[0], second_calls[1])
        with self.store.transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM jade_mission_checkpoints").fetchone()[0], 2)

    async def test_restart_unknown_effect_not_replayed_and_safe_queue_paused(self):
        async def run(context):
            self.fail("restart must not automatically run any work")
        plan = MissionPlan("diagnostic", 1, (MissionStep("read", run),), MissionLimits(8, 120, 0, 0))
        engine = MissionEngine(self.store, (plan,), can_start=lambda: False)
        await engine.start()
        engine.command(owner("!jade-mission lancer diagnostic", "a"))
        engine.command(owner("!jade-mission lancer diagnostic", "b"))
        rows = self.rows()
        await engine.close()
        with self.store.transaction() as db:
            db.execute("UPDATE jade_missions SET state='running',replay_safe=0,inflight_token='fixture' WHERE id=?",
                       (rows[0]["id"],))
        recovered = MissionEngine(self.store, (plan,))
        await recovered.start()
        self.addAsyncCleanup(recovered.close)
        self.assertEqual({r["id"]: r["state"] for r in self.rows()},
                         {rows[0]["id"]: "unknown", rows[1]["id"]: "paused"})
        self.assertIn("refusée", recovered.command(owner("!jade-mission reprendre " + rows[0]["id"])))
        self.assertIn("paused", recovered.command(owner("!jade-mission état " + rows[1]["id"])))

    async def test_cancel_running_never_commits_late_result(self):
        started = asyncio.Event()
        async def run(context):
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                return {"late": True}
        engine = await self.build([MissionStep("read", run)])
        engine.command(owner("!jade-mission lancer diagnostic"))
        await asyncio.wait_for(started.wait(), 2)
        identifier = self.rows()[0]["id"]
        engine.command(owner("!jade-mission annuler " + identifier))
        await self.state("cancelled")
        with self.store.transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM jade_mission_checkpoints").fetchone()[0], 0)

    async def test_paid_plan_denied_before_any_call(self):
        async def run(context):
            self.fail("paid plan ran")
        engine = await self.build([MissionStep("paid", run, replay_safe=False, provider_calls=1, cost_micros=100)],
                                  limits=MissionLimits(4, 60, 1, 100))
        self.assertIn("indisponible", engine.command(owner("!jade-mission lancer diagnostic")))
        self.assertEqual(self.rows(), [])

    async def test_real_runtime_dialogues_while_mission_is_waiting(self):
        from src.jade_runtime.dialogue import Dialogue
        from src.jade_runtime.orchestrator import Runtime
        entered, release = asyncio.Event(), asyncio.Event()
        calls, replies = [], []
        class Backend:
            async def complete(self, messages):
                calls.append(messages[-1]["content"])
                return "normal"
        async def deliver(reply):
            replies.append(reply.text)
        async def run(context):
            entered.set()
            await release.wait()
            return {"done": True}
        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver, max_generating=2, drop_classic_busy=True)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        engine = await self.build([MissionStep("read", run)])
        runtime.missions = engine
        admitted = await runtime.submit(owner("!jade-mission lancer diagnostic"))
        await asyncio.wait_for(admitted.finished, 2)
        await asyncio.wait_for(entered.wait(), 2)
        normal = await runtime.submit(owner("question normale"))
        await asyncio.wait_for(normal.finished, 2)
        self.assertEqual(len(calls), 1)
        self.assertEqual(replies[-1], "normal")
        self.assertEqual(self.rows()[0]["state"], "running")
        release.set()
        await self.state("succeeded")


    async def test_routine_draft_activation_order_and_revocation(self):
        calls = []
        allowed = False
        async def first(context):
            calls.append("first")
            return {"first": True}
        async def second(context):
            calls.append("second")
            return {"second": True}
        engine = await self.build([MissionStep("first", first), MissionStep("second", second)],
                                  can_start=lambda: allowed)
        def cmd(raw, mid=""):
            return engine.command(owner("!jade-routine " + raw, mid))
        self.assertIn("refusée", engine.command(Incoming(
            "discord", "Goldaj", "!jade-routine proposer bilan first", account_id="42", private_channel=True)))
        self.assertIn("refusée", cmd("simuler bilan first,first"))
        self.assertIn("Simulation", cmd("simuler bilan second,first"))
        self.assertIn("Aucune", cmd("liste"))
        self.assertIn("Brouillon", cmd("proposer bilan second,first"))
        self.assertIn("inconnue", cmd("lancer bilan"))
        self.assertIn("refusée", cmd("activer bilan 2"))
        self.assertIn("active", cmd("activer bilan 1"))
        self.assertIn("refusée", cmd("proposer bilan first"))
        self.assertIn("enregistrée", cmd("lancer bilan", "routine-once"))
        self.assertIn("déjà", cmd("lancer bilan", "routine-once"))
        self.assertEqual(calls, [])
        allowed = True
        engine.notify()
        await self.state("succeeded")
        self.assertEqual(calls, ["second", "first"])
        allowed = False
        self.assertIn("enregistrée", cmd("lancer bilan", "routine-second"))
        queued = await self.state("queued")
        self.assertIn("pause", cmd("pause bilan"))
        await self.state("cancelled", identifier=queued["id"])
        self.assertIn("inconnue", cmd("lancer bilan"))
        self.assertIn("v2", cmd("proposer bilan first"))
        self.assertIn("refusée", cmd("activer bilan 1"))
        self.assertIn("active", cmd("activer bilan 2"))
        self.assertEqual(calls, ["second", "first"])

    async def test_routine_pause_discards_inflight_result(self):
        started, release = asyncio.Event(), asyncio.Event()
        async def step(context):
            started.set()
            await release.wait()
            return {"late": True}
        engine = await self.build([MissionStep("read", step)])
        for raw in ("proposer test read", "activer test 1", "lancer test"):
            engine.command(owner("!jade-routine " + raw))
        await asyncio.wait_for(started.wait(), 2)
        engine.command(owner("!jade-routine pause test"))
        release.set()
        await self.state("cancelled")
        with self.store.transaction() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM jade_mission_checkpoints").fetchone()[0], 0)
