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
    def test_interactive_console_is_not_inherited_by_git(self):
        from unittest.mock import patch
        index = SourceIndex(Path.cwd())
        with patch("subprocess.run") as run:
            run.return_value.stdout = b""
            index._git("rev-parse", "HEAD")
            self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)
            index._git("cat-file", "--batch", stdin=b"HEAD\n")
            self.assertIsNone(run.call_args.kwargs["stdin"])
            self.assertEqual(run.call_args.kwargs["input"], b"HEAD\n")

    def test_project_search_is_versioned_sourced_and_compares_commits(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            def git(*args):
                return subprocess.run(["git", "-C", str(root), *args], check=True,
                                      capture_output=True, text=True, timeout=10).stdout.strip()

            git("init", "-q", "-b", "main")
            git("config", "user.name", "Synthetic fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("config", "commit.gpgsign", "false")
            guide = root / "docs/backlog/README.md"
            guide.parent.mkdir(parents=True)
            guide.write_text("Météo à étudier\n", encoding="utf-8")
            (guide.parent / "secret.md").write_text("Météo clandestine\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "guide")
            initial = git("rev-parse", "HEAD")
            git("checkout", "-qb", "develop")
            index = SourceIndex(root, project_folders=json.dumps({"sample": str(root)}))
            self.assertEqual(index.query("project_search", "méTéo")["revision"], initial)
            guide.write_text("# Météo de la chambre\npassword = 'fixture-nonpubliable'\n", encoding="utf-8")
            (root / "main.py").write_text("def update_weather(): pass\n", encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "chambre")
            guide.write_text("Météo non validée\n", encoding="utf-8")
            matches = index.query("project_search", "meteo chambre")
            self.assertEqual(matches["revision"], git("rev-parse", "HEAD"))
            self.assertEqual(matches["matches"], [{"path": "docs/backlog/README.md", "type": "backlog",
                                                  "line": 1, "text": "# Météo de la chambre"}])
            self.assertNotIn("clandestine", str(index.query("project_search", "meteo")))
            self.assertNotIn("fixture-nonpubliable", str(index.query("project_search", "password")))
            self.assertEqual(index.query("project_search", "fixture-nonpubliable")["matches"], [])
            self.assertEqual(index.query("source_search", "update_weather")["matches"][0]["path"], "main.py")
            self.assertEqual(index.query("source_search", "unknown_function")["matches"], [])
            self.assertEqual(index.query("source_search", "update_weather", project="sample")["status"], "refusé")
            self.assertEqual(index.query("project_search", "meteo", project="sample")["project"], "sample")
            self.assertEqual(index.query("project_changes", "", project="../other")["status"], "refusé")
            summary = index.query("project_changes", "")
            self.assertEqual(summary["baseline"], initial)
            self.assertEqual([x["change"] for x in summary["matches"]], ["modification", "ajout"])
            detail = index.query("project_changes", "docs/backlog/README.md", project="jade@previous")
            self.assertEqual(detail["base_ref"], "previous")
            self.assertEqual({x["change"] for x in detail["matches"]}, {"ajout", "retrait"})
            self.assertNotIn("fixture-nonpubliable", str(detail))
            self.assertEqual(index.query("project_changes", "", project="sample")["matches"],
                             summary["matches"][:1])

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
