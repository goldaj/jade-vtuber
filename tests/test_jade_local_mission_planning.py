"""Local-only dormant mission engine: all providers synthetic, private SQLite."""
import asyncio
import json
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.action_contracts import MissionLimits
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.mission_engine import MissionEngine, MissionPlan, MissionStep
from src.jade_runtime.mission_planning import parse_recipe


def owner(text, channel="private", message_id=""):
    return Incoming("mobile", "Goldaj", text, channel=channel, message_id=message_id, force_reply=True)


def recipe(*steps):
    return json.dumps({"version": 1, "max_seconds": 120,
                       "steps": [{"action": action, "instruction": instruction} for action, instruction in steps]})


class LocalBackend:
    local_only = True
    revision = "fixture-v1"
    def __init__(self):
        self.plans = []
        self.reasoning = []
        self.recipe = recipe(("diagnostic.read", ""), ("local.reason", "Résume le résultat."))
    async def propose_plan(self, goal, **options):
        self.plans.append((goal, options))
        return self.recipe
    async def reason(self, goal, instruction, **options):
        self.reasoning.append((goal, instruction, options))
        return "Conclusion locale synthétique."


class LocalMissionPlanningTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = MemoryStore(Path(tmp.name).resolve() / "memory.sqlite3")
        self.store.enable(("microphone", "goldaj"))
        self.backend = LocalBackend()
        self.now = 1800000000
        self.allowed = True
        self.reads = []
        async def read(context):
            self.reads.append(context.operation_id)
            return {"diagnostic": "fixture"}
        self.plan = MissionPlan("diagnostic", 1, (MissionStep("read", read),),
                                MissionLimits(8, 120, 0, 0))

    async def start(self):
        engine = MissionEngine(self.store, (self.plan,), local_backend=self.backend,
                               clock=lambda: self.now, can_start=lambda: self.allowed)
        await engine.start()
        self.addAsyncCleanup(engine.close)
        return engine

    def rows(self, table="jade_missions"):
        with self.store.transaction() as db:
            return [dict(row) for row in db.execute("SELECT * FROM " + table)]

    async def until(self, condition):
        async with asyncio.timeout(2):
            while not condition():
                await asyncio.sleep(.005)

    async def test_proposal_confirmation_and_checkpoint_context(self):
        engine = await self.start()
        incoming = owner("Prépare un bilan local", message_id="once")
        proposal = await engine.propose_custom(incoming)
        self.assertEqual(proposal["status"], "confirmation_requise")
        self.assertEqual(proposal["max_cost_micros"], 0)
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.reads, [])
        self.assertEqual(self.backend.reasoning, [])
        duplicate = await engine.propose_custom(incoming)
        self.assertEqual(duplicate["draft_id"], proposal["draft_id"])
        self.assertEqual(len(self.backend.plans), 1)
        self.assertIn("inconnu", engine.command(owner(proposal["confirm"], channel="other")))
        self.assertEqual(self.rows(), [])
        self.allowed = False
        self.assertIn("enregistrée", engine.command(owner(proposal["confirm"])))
        self.assertIn("déjà", engine.command(owner(proposal["confirm"])))
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.rows()[0]["state"], "queued")
        self.assertIn("nouveau brouillon", engine.command(owner("!jade-mission lancer custom." + proposal["draft_id"])))
        self.allowed = True
        engine.notify()
        await self.until(lambda: self.rows()[0]["state"] == "succeeded")
        self.assertEqual(len(self.reads), 1)
        self.assertEqual(len(self.backend.reasoning), 1)
        goal, instruction, options = self.backend.reasoning[0]
        self.assertEqual(goal, incoming.text)
        self.assertEqual(instruction, "Résume le résultat.")
        self.assertEqual(options["checkpoints"], (("step01", '{"diagnostic":"fixture"}'),))
        self.assertEqual(self.rows()[0]["reserved_calls"], 0)
        self.assertEqual(self.rows()[0]["reserved_cost"], 0)
        details = engine.observations(owner("Résultat"), self.rows()[0]["id"])
        self.assertEqual(details["checkpoints"][-1]["result"]["text"], "Conclusion locale synthétique.")

    async def test_refusal_expiry_and_provider_revision(self):
        engine = await self.start()
        other = Incoming("discord", "Goldaj", "Faux objectif", account_id="42", private_channel=True)
        self.assertEqual((await engine.propose_custom(other))["status"], "refusé")
        self.assertEqual(self.backend.plans, [])
        proposal = await engine.propose_custom(owner("Objectif"))
        self.now += 301
        self.assertIn("inconnu", engine.command(owner(proposal["confirm"])))
        proposal = await engine.propose_custom(owner("Autre objectif"))
        self.backend.revision = "changed"
        self.assertIn("refusée", engine.command(owner(proposal["confirm"])))
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.backend.reasoning, [])
        self.backend.revision = "fixture-v1"
        self.assertIn("refusé", engine.command(owner("!jade-mission refuser " + proposal["draft_id"])))
        self.assertEqual(self.rows("jade_mission_drafts"), [])

    async def test_restart_no_automatic_execution_and_explicit_recovery(self):
        engine = await self.start()
        proposal = await engine.propose_custom(owner("Objectif"))
        self.allowed = False
        engine.command(owner(proposal["confirm"]))
        mission = self.rows()[0]["id"]
        await engine.close()
        self.allowed = True
        engine = await self.start()
        self.assertEqual(self.rows()[0]["state"], "paused")
        self.assertEqual(self.reads, [])
        self.assertIn("remise", engine.command(owner("!jade-mission reprendre " + mission)))
        await self.until(lambda: self.rows()[0]["state"] == "succeeded")
        self.assertEqual(len(self.reads), 1)
        self.assertEqual(len(self.backend.reasoning), 1)

    async def test_nonlocal_and_untrusted_recipes_are_never_admitted(self):
        self.backend.local_only = "true"
        with self.assertRaises(ValueError):
            MissionEngine(self.store, (self.plan,), local_backend=self.backend)
        self.backend.local_only = True
        engine = await self.start()
        for bad in (recipe(("shell.execute", "commande")), recipe(("diagnostic.read", "paramètre interdit")),
                    '{"version":1,"version":1,"max_seconds":60,"steps":[]}',
                    recipe(*[("local.reason", "calcul")] * 9)):
            self.backend.recipe = bad
            self.assertEqual((await engine.propose_custom(owner("Objectif")) )["status"], "indisponible")
        self.assertEqual(self.rows("jade_mission_drafts"), [])
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.backend.reasoning, [])

    async def test_revocation_during_planning_discards_the_draft(self):
        engine = await self.start()
        valid = True
        async def propose(goal, **options):
            nonlocal valid
            valid = False
            return self.backend.recipe
        self.backend.propose_plan = propose
        answer = await engine.propose_custom(owner("Objectif"), valid=lambda: valid)
        self.assertEqual(answer["status"], "annulé")
        self.assertEqual(self.rows("jade_mission_drafts"), [])
        self.assertEqual(self.rows(), [])

    async def test_planning_serializes_worker_and_is_cancelled_on_shutdown(self):
        engine = await self.start()
        entered = asyncio.Event()
        stopped = asyncio.Event()
        release = asyncio.Event()
        async def hold(goal, **options):
            entered.set()
            try:
                await release.wait()
                return self.backend.recipe
            finally:
                stopped.set()
        self.backend.propose_plan = hold
        task = asyncio.create_task(engine.propose_custom(owner("Objectif")))
        try:
            await asyncio.wait_for(entered.wait(), 2)
            self.assertEqual((await engine.propose_custom(owner("Autre")))["status"], "occupé")
            self.assertIn("enregistrée", engine.command(owner("!jade-mission lancer diagnostic")))
            engine.notify()
            await asyncio.sleep(.02)
            self.assertEqual(self.reads, [])
            self.assertEqual(self.rows()[0]["state"], "queued")
            await engine.close()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertTrue(stopped.is_set())
            self.assertEqual(self.rows("jade_mission_drafts"), [])
            self.assertEqual(self.reads, [])
        finally:
            release.set()
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    def test_strict_envelope_canonicalization(self):
        good = recipe(("local.reason", " Résume. "))
        self.assertEqual(parse_recipe(good, {"local.reason"}).steps[0].instruction, "Résume.")
        with self.assertRaises(ValueError):
            parse_recipe('{"version":true,"max_seconds":30,"steps":[{"action":"local.reason","instruction":"x"}]}',
                         {"local.reason"})
