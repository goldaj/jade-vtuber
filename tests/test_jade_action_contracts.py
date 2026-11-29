import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from src.jade_runtime.action_contracts import (ActionSpec, ActionInvocation, MissionLimits,
    MissionState, Risk, RUNTIME_ACTION_SPECS, valid_transition)
from src.jade_runtime.source_index import SourceIndex


class FutureContractsTests(unittest.TestCase):
    def test_action_and_mission_rules(self):
        with self.assertRaises(ValueError):
            ActionSpec("device.command", Risk.EXTERNAL_EFFECT, "external", True, False, 5)
        self.assertEqual(len({s.identifier for s in RUNTIME_ACTION_SPECS}), len(RUNTIME_ACTION_SPECS))
        self.assertTrue(valid_transition(MissionState.QUEUED, MissionState.RUNNING))
        self.assertFalse(valid_transition(MissionState.UNKNOWN, MissionState.RUNNING))
        self.assertFalse(valid_transition(MissionState.SUCCEEDED, MissionState.QUEUED))
        self.assertTrue(valid_transition(MissionState.WAITING_APPROVAL, MissionState.CANCELLED))
        self.assertEqual(MissionLimits(4, 60, 0, 0).max_provider_calls, 0)
        for args in ((1, 10, 1, 0), (0, 10, 0, 0), (True, 10, 0, 0)):
            with self.assertRaises(ValueError):
                MissionLimits(*args)
        with self.assertRaises(ValueError):
            ActionInvocation("shell;run", "a" * 20, "1" * 64)


@unittest.skipUnless(shutil.which("git"), "Git not installed")
class SourceIndexTests(unittest.TestCase):
    def test_reads_only_committed_allowed_blobs_and_indexed_symbols(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def git(*args):
                return subprocess.run(["git", "-C", str(root), *args], check=True,
                                      capture_output=True, text=True, timeout=10).stdout.strip()
            git("init", "-q")
            git("config", "user.name", "Synthetic fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("config", "commit.gpgsign", "false")
            allowed = root / "src/jade_runtime/sample.py"
            allowed.parent.mkdir(parents=True)
            allowed.write_text("from .memory_service import MemoryService\nclass Example:\n    def run(self):\n        return 'committed'\n", encoding="utf-8")
            (allowed.parent / "private_example.py").write_text("private fixture", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "test fixture")
            sha = git("rev-parse", "HEAD")
            allowed.write_text("raise RuntimeError('uncommitted')", encoding="utf-8")
            (allowed.parent / "untracked.py").write_text("not tracked", encoding="utf-8")
            index = SourceIndex(root)
            result = index.query("source_list", "sample")
            self.assertEqual(result["revision"], sha)
            self.assertEqual(result["paths"], ["src/jade_runtime/sample.py"])
            self.assertEqual(index.query("source_read", "src/jade_runtime/private_example.py")["status"], "refusé")
            self.assertEqual(index.query("source_read", "src/jade_runtime/untracked.py")["status"], "refusé")
            source = index.query("source_read", "src/jade_runtime/sample.py")
            self.assertIn("committed", json.dumps(source))
            self.assertNotIn("uncommitted", json.dumps(source))
            symbols = index.query("source_symbols", "src/jade_runtime/sample.py")
            self.assertIn("Example.run", [item["name"] for item in symbols["symbols"]])
            self.assertIn(".memory_service", [item["name"] for item in symbols["symbols"]])
            self.assertEqual(index.query("source_read", "../main.py")["status"], "refusé")
