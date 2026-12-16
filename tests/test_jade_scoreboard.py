import json
from pathlib import Path
import tempfile
import unittest

from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.runtime_actions import RuntimeActions


class ScoreboardTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.store = MemoryStore(Path(work.name).resolve() / "m.sqlite3")
        owner = ("microphone", "goldaj")
        self.store.enable(owner)
        self.store.enable(("discord", "42"))
        self.store.complete_link(("discord", "42"), self.store.begin_link(owner))
        self.now = 1800000000
        self.actions = RuntimeActions(self.store, clock=lambda: self.now)
        self.mobile = Incoming("mobile", "Goldaj", "Partie", channel="test", message_id="a")
        self.voice = Incoming("discord_voice", "Alice", "Score", speaker_id=42, channel="7", message_id="b")
        self.other = Incoming("discord", "Goldaj", "Question", account_id="unknown")
        self.create = {"title": "Manche d’hiver", "teams": ["Jaunes", "Verts"]}

    async def call(self, target="", value="", offset=0, source=None):
        write = isinstance(value, dict)
        return await self.actions.for_turn(source or self.mobile)(json.dumps({
            "operation": "match_update" if write else "match_read", "target": target,
            "value": json.dumps(value) if write else value, "offset": offset}))

    async def test_follow_announcements_across_devices_and_restart(self):
        self.assertIn("match_update", self.actions.note(guide="partie"))
        self.assertEqual((await self.call())["status"], "introuvable")
        new = await self.call("new", self.create)
        ident = new["id"]
        self.assertFalse((await self.call("new", self.create))["changed"])
        self.assertEqual((await self.call("new", self.create, source=self.voice))["status"], "partie_en_cours")
        self.now += 20
        first = await self.call(ident, {"kind": "score", "scores": [2, 0]}, source=self.voice)
        self.assertEqual(first["leaders"], ["Jaunes"])
        late = await self.call(ident, {"kind": "score", "scores": [0, 1]})
        self.assertEqual(late["status"], "score_modifié")
        self.assertFalse(late["changed"])
        self.assertEqual(late["scores"], [2, 0])
        self.assertFalse((await self.call(ident, {"kind": "score", "scores": [2, 0]}, 1))["changed"])
        self.now += 16
        tie = await self.call(ident, {"kind": "score", "scores": [2, 2]}, 1)
        self.assertEqual(tie["cue"], "égalité en tête")
        self.now += 20
        await self.call(ident, {"kind": "moment", "note": "Sauvetage sur la ligne"}, 2)
        finish = await self.call(ident, {"kind": "finish", "scores": [2, 3]}, 3)
        self.assertEqual(finish["leaders"], ["Verts"])
        self.actions = RuntimeActions(self.store, clock=lambda: self.now)
        self.assertTrue((await self.call(source=self.other))["finished"])
        clips = (await self.call(ident, "clips"))["events"]
        self.assertEqual(len(clips), 3)
        self.assertEqual(clips[0]["suggested_clip_seconds"], [26, 40])
        self.assertEqual(clips[1]["note"], "Sauvetage sur la ligne")
        self.assertEqual((await self.call(ident))["next_offset"], 4)
        self.assertEqual((await self.call(ident, "", 4))["events"][0]["kind"], "start")
        self.assertFalse((await self.call("new", self.create))["changed"])
        second = await self.call("new", self.create, source=self.voice)
        self.assertNotEqual(second["id"], ident)
        self.assertEqual([x["id"] for x in (await self.call("", "history"))["matches"]], [second["id"], ident])

    async def test_correction_removes_wrong_highlight_and_bad_updates_do_not_mutate_scores(self):
        self.assertEqual((await self.call("new", self.create, source=self.other))["status"], "refusé")
        for teams in (["Tom"], ["Tom", "TOM"], ["Tom", 4]):
            self.assertEqual((await self.call("new", {**self.create, "teams": teams}))["status"], "refusé")
        new = await self.call("new", {**self.create, "scores": [2, 0]})
        ident = new["id"]
        for data in ({"scores": [True, 1]}, {"scores": [1]}, {"note": "x"}, {"scores": [3, 5], "other": 1}):
            self.assertEqual((await self.call(ident, {"kind": "score", **data}))["status"], "refusé")
        self.assertEqual((await self.call(ident, {"kind": "score", "scores": [2, 4]}))["cue"],
                         "changement en tête")
        await self.call(ident, {"kind": "correction", "scores": [2, 1]}, 1)
        self.assertFalse((await self.call(ident, "clips"))["events"])
        self.assertEqual((await self.call())["scores"], [2, 1])
