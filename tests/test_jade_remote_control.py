"""Offline coverage for the private PyCharm Run control plane."""
import asyncio
import http.client
import json
from pathlib import Path
import threading
import tempfile
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from src.jade_runtime import remote_pycharm
from src.jade_runtime.remote_control import ControlService


class GitUpdateTests(unittest.TestCase):
    def test_reject_invalid_branch_name(self):
        for branch in ("", "-bad", "HEAD", "@"):
            with self.assertRaisesRegex(remote_pycharm.GitRefusal, "invalid_branch"):
                remote_pycharm.validate_branch(Path("."), branch)


@unittest.skipUnless(shutil.which("git"), "Git required for local integration tests")
class RealGitUpdateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.origin, self.checkout = root / "origin", root / "checkout"
        self.origin.mkdir()
        self.run_git(self.origin, "init", "-b", "develop")
        self.run_git(self.origin, "config", "user.email", "test@example.invalid")
        self.run_git(self.origin, "config", "user.name", "Test")
        for name in ("runtime.txt", "local.txt"):
            (self.origin / name).write_text("old\n", encoding="utf-8")
        self.run_git(self.origin, "add", ".")
        self.run_git(self.origin, "commit", "-m", "initial")
        self.run_git(root, "clone", str(self.origin), str(self.checkout))
        (self.origin / "runtime.txt").write_text("new\n", encoding="utf-8")
        self.run_git(self.origin, "commit", "-am", "update")

    def run_git(self, root, *args):
        return subprocess.run(["git", "-C", str(root), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def test_mobile_release_restores_only_ready_code_and_keeps_git_and_memory(self):
        for name in ("main.py", "prompt_chat.txt", "src/jade_runtime/memory_store.py",
                     "tools/tool.py", "config/profile.toml", "jade-modeling/3d/model/jade.glb",
                     "poetry.lock"):
            path = self.origin / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("SCHEMA_VERSION = 9\n", encoding="utf-8")
        self.run_git(self.origin, "add", ".")
        self.run_git(self.origin, "commit", "-m", "ready")
        self.run_git(self.checkout, "pull", "--ff-only")
        logs = Path(self.tmp.name) / "logs"
        with patch.object(remote_pycharm, "_WindowsJob"):
            manager = remote_pycharm.PycharmManager(self.checkout, "x" * 40, log_dir=logs)
        self.addCleanup(manager.file_handler.close)
        self.addCleanup(lambda: manager.snapshot and manager.snapshot.cleanup())
        (self.checkout / ".env").write_text("private\n", encoding="utf-8")
        first = self.run_git(self.checkout, "rev-parse", "HEAD")
        manager.state.update(branch="develop", checkout_sha=first, sha=first, fallback=False)
        def launch(snapshot=None, revision=None):
            if manager.snapshot:
                manager.snapshot.cleanup()
            manager.snapshot = snapshot
            head = self.run_git(self.checkout, "rev-parse", "HEAD")
            manager.state.update(branch="develop", sha=revision or head, checkout_sha=head,
                                 fallback=bool(snapshot), rollback_sha=None, ready=False)

        with patch.object(manager, "_start_child", side_effect=launch), \
                patch.object(manager, "_stop_child") as stop, \
                patch.object(manager, "_wait_ready") as ready:
            manager._confirm()
            self.assertFalse(manager.request("rollback"))
            (self.origin / "main.py").write_text("SCHEMA_VERSION = 10\n", encoding="utf-8")
            self.run_git(self.origin, "commit", "-am", "second")
            manager._restart("update", "develop")
            second = self.run_git(self.checkout, "rev-parse", "HEAD")
            self.assertEqual(manager.status()["rollback_sha"], first)
            self.assertEqual(manager.releases.ready, [second, first])
            (self.checkout / "main.py").write_text("unsaved\n", encoding="utf-8")
            stop.reset_mock()
            manager._restart("rollback")
            stop.assert_not_called()
            self.assertEqual(manager.status()["error"], "rollback_checkout_changed")
            (self.checkout / "main.py").write_bytes((self.origin / "main.py").read_bytes())
            self.assertTrue(manager.request("rollback"))
            manager._restart(*manager.commands.get_nowait())
            self.assertEqual(manager.status()["result"], "rolled_back")
            self.assertEqual(manager.status()["sha"], first)
            self.assertFalse(manager.request("rollback"))
            self.assertEqual(manager.status()["checkout_sha"], second)
            restored = Path(manager.snapshot.name)
            self.assertFalse((restored / ".env").exists())
            self.assertIn("= 9", (restored / "main.py").read_text())
            self.assertEqual(self.run_git(self.checkout, "branch", "--show-current"), "develop")
            self.assertEqual(self.run_git(self.checkout, "rev-parse", "HEAD"), second)
            manager._restart("restart")
            self.assertFalse(restored.exists())
            self.assertEqual(manager.status()["sha"], second)
            self.assertEqual(manager.releases.ready, [second, first])

            (self.origin / "main.py").write_text("raise SystemExit(1)\n", encoding="utf-8")
            self.run_git(self.origin, "commit", "-am", "broken")
            ready.side_effect = [RuntimeError("jade_exited_on_start"), None]
            manager._restart("update", "develop")
            self.assertEqual(manager.status()["result"], "recovered")
            self.assertEqual(manager.status()["error"], "jade_exited_on_start")
            self.assertEqual(manager.status()["sha"], second)
            self.assertEqual(manager.releases.ready, [second, first])
            self.assertTrue(manager.status()["ready"])
            self.assertEqual((self.checkout / ".env").read_text(), "private\n")
            for path, error in (("src/jade_runtime/memory_store.py", "memory_schema"),
                                ("poetry.lock", "dependencies_or_model")):
                (self.origin / path).write_text("SCHEMA_VERSION = 10\n", encoding="utf-8")
                self.run_git(self.origin, "commit", "-am", "incompatible")
                self.run_git(self.checkout, "pull", "--ff-only")
                with self.assertRaisesRegex(RuntimeError, error):
                    manager.releases.prepare(second, self.run_git(self.checkout, "rev-parse", "HEAD"), ())

    def test_preserves_unrelated_tracked_and_untracked_files(self):
        (self.checkout / "local.txt").write_text("mine\n", encoding="utf-8")
        (self.checkout / "private.txt").write_text("private\n", encoding="utf-8")
        plan = remote_pycharm.plan_branch_update(self.checkout)
        remote_pycharm.apply_branch_update(self.checkout, plan)
        self.assertEqual(self.run_git(self.checkout, "rev-parse", "HEAD"), plan.target)
        self.assertEqual((self.checkout / "local.txt").read_text(), "mine\n")
        self.assertEqual((self.checkout / "private.txt").read_text(), "private\n")
        self.assertEqual((self.checkout / "runtime.txt").read_text(), "new\n")

    def test_conflicting_local_change_is_not_overwritten(self):
        (self.checkout / "runtime.txt").write_text("mine\n", encoding="utf-8")
        plan = remote_pycharm.plan_branch_update(self.checkout)
        with self.assertRaisesRegex(remote_pycharm.GitRefusal, "git_merge_failed"):
            remote_pycharm.apply_branch_update(self.checkout, plan)
        self.assertEqual(self.run_git(self.checkout, "rev-parse", "HEAD"), plan.before)
        self.assertEqual((self.checkout / "runtime.txt").read_text(), "mine\n")

    def create_remote_feature(self):
        self.run_git(self.origin, "switch", "-c", "chantier/test")
        (self.origin / "runtime.txt").write_text("feature\n", encoding="utf-8")
        self.run_git(self.origin, "commit", "-am", "feature")
        self.run_git(self.origin, "switch", "develop")

    def test_catalog_lists_origin_and_labels_tracking_refs_on_failure(self):
        self.create_remote_feature()
        self.assertEqual(remote_pycharm.branch_catalog(self.checkout),
                         {"branches":["chantier/test","develop"], "source":"origin", "error":None})
        self.run_git(self.checkout, "fetch", "origin")
        with patch.object(remote_pycharm, "remote_branches",
                          side_effect=remote_pycharm.GitRefusal("git_ls_remote_failed: private detail")):
            result = remote_pycharm.branch_catalog(self.checkout)
        self.assertEqual(result, {"branches":["chantier/test","develop"],
                                 "source":"tracking_refs", "error":"git_ls_remote_failed"})
        self.assertNotIn("HEAD", result["branches"])

    def test_remote_branch_switch_and_return_without_cross_branch_merge(self):
        self.create_remote_feature()
        self.assertEqual(remote_pycharm.remote_branches(self.checkout), ["chantier/test", "develop"])
        source = self.run_git(self.checkout, "rev-parse", "HEAD")
        plan = remote_pycharm.plan_branch_update(self.checkout, "chantier/test")
        self.assertEqual(self.run_git(self.checkout, "branch", "--show-current"), "develop")
        remote_pycharm.apply_branch_update(self.checkout, plan)
        self.assertEqual(self.run_git(self.checkout, "branch", "--show-current"), "chantier/test")
        self.assertEqual(self.run_git(self.checkout, "rev-parse", "HEAD"), plan.target)
        self.assertEqual(self.run_git(self.checkout, "rev-parse", "develop"), source)
        self.assertEqual((self.checkout / "runtime.txt").read_text(), "feature\n")
        back = remote_pycharm.plan_branch_update(self.checkout, "develop")
        remote_pycharm.apply_branch_update(self.checkout, back)
        self.assertEqual(self.run_git(self.checkout, "branch", "--show-current"), "develop")
        self.assertEqual((self.checkout / "runtime.txt").read_text(), "new\n")

    def test_switch_refuses_dirty_checkout_before_or_after_fetch(self):
        self.create_remote_feature()
        dirty = self.checkout / "local.txt"
        dirty.write_text("mine\n", encoding="utf-8")
        with self.assertRaisesRegex(remote_pycharm.GitRefusal, "clean_checkout"):
            remote_pycharm.plan_branch_update(self.checkout, "chantier/test")
        self.run_git(self.checkout, "restore", "local.txt")
        plan = remote_pycharm.plan_branch_update(self.checkout, "chantier/test")
        dirty.write_text("mine\n", encoding="utf-8")
        with self.assertRaisesRegex(remote_pycharm.GitRefusal, "clean_checkout"):
            remote_pycharm.apply_branch_update(self.checkout, plan)
        self.assertEqual(dirty.read_text(), "mine\n")
        self.assertEqual(self.run_git(self.checkout, "branch", "--show-current"), "develop")

    def test_refuse_local_target_with_unpublished_commit(self):
        self.create_remote_feature()
        self.run_git(self.checkout, "config", "user.email", "test@example.invalid")
        self.run_git(self.checkout, "config", "user.name", "Test")
        self.run_git(self.checkout, "switch", "-c", "chantier/test")
        self.run_git(self.checkout, "commit", "--allow-empty", "-m", "unpublished")
        local = self.run_git(self.checkout, "rev-parse", "HEAD")
        self.run_git(self.checkout, "switch", "develop")
        with self.assertRaisesRegex(remote_pycharm.GitRefusal, "not_fast_forward"):
            remote_pycharm.plan_branch_update(self.checkout, "chantier/test")
        self.assertEqual(self.run_git(self.checkout, "rev-parse", "chantier/test"), local)

    def test_git_error_is_reported_without_remote_credentials(self):
        with patch.object(remote_pycharm.subprocess, "run", return_value=SimpleNamespace(
                returncode=1, stderr="fatal: authentication failed https://user:secret@example.invalid/repo")):
            with self.assertRaisesRegex(remote_pycharm.GitRefusal, "authentication failed") as error:
                remote_pycharm.git(self.checkout, "fetch", "origin")
        self.assertNotIn("secret", str(error.exception))


class CustomRunOptionsTests(unittest.TestCase):
    def test_manager_starts_child_with_exact_pycharm_flags(self):
        expected = ("--live", "--discord", "--discord-voice", "--voice", "--mobile")
        with tempfile.TemporaryDirectory() as folder, \
             patch.object(remote_pycharm, "_WindowsJob") as job, \
             patch.object(remote_pycharm, "git", side_effect=["abc123", "develop"]), \
             patch.object(remote_pycharm.subprocess, "Popen") as popen:
            child = popen.return_value
            child.pid = 12345
            child.stdout = None
            manager = remote_pycharm.PycharmManager(
                Path(folder), "x" * 40, log_dir=Path(folder), flags=expected)
            try:
                manager._start_child()
                self.assertEqual(popen.call_args.args[0][-len(expected):], list(expected))
                self.assertNotIn("--avatar", popen.call_args.args[0])
                self.assertEqual(manager.status()["pid"], 12345)
                job.return_value.assign.assert_called_once_with(child)
            finally:
                manager.file_handler.close()
                manager.job.close()

    def test_queue_keeps_selected_branch_and_refuses_concurrent_request(self):
        with tempfile.TemporaryDirectory() as folder:
            manager = remote_pycharm.PycharmManager(Path(folder), "x" * 40, log_dir=Path(folder))
            try:
                self.assertFalse(manager.request("restart", "main"))
                self.assertTrue(manager.request("update", "chantier/test"))
                self.assertFalse(manager.request("update", "main"))
                self.assertEqual(manager.commands.get_nowait(), ("update", "chantier/test"))
            finally:
                manager.file_handler.close()
                manager.job.close()

    def test_manager_rejects_unexpected_flags(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                remote_pycharm.PycharmManager(
                    Path(folder), "x" * 40, log_dir=Path(folder),
                    flags=("--discord", "--arbitrary-command"))


class RuntimeStopTests(unittest.TestCase):
    def test_pycharms_stop_flag_is_not_a_global_runtime_setting(self):
        # A separate process only reacts when its own private flag is present.
        with tempfile.TemporaryDirectory() as folder:
            flag = Path(folder) / "stop.flag"
            flag.touch()
            from main import _watch_runner_stop, _RunnerStopRequested
            with self.assertRaises(_RunnerStopRequested):
                asyncio.run(_watch_runner_stop(str(flag)))

    def test_manager_does_not_create_another_jade_without_pycharm_run(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(remote_pycharm, "git", return_value="abc123"):
                manager = remote_pycharm.PycharmManager(
                    Path(folder), "x" * 40, log_dir=Path(folder))
            try:
                status = manager.status()
                self.assertFalse(status["running"])
                self.assertTrue(status["pycharm_run"])
                self.assertIsNone(status["branch"])
            finally:
                manager.file_handler.close()
                manager.job.close()


class ControlTests(unittest.TestCase):
    def test_controller_rejects_wrong_credentials_and_non_tailscale_origin(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                ControlService(Path(folder), owner="owner@example.com",
                               origin="http://example.com", mobile_token="x"*40,
                               ipc_token="y"*40, log_dir=Path(folder))

    def test_when_pycharm_is_closed_the_controller_reports_offline(self):
        with tempfile.TemporaryDirectory() as folder:
            service = ControlService(Path(folder), owner="owner@example.com",
                origin="https://jade.example.ts.net", mobile_token="x"*40,
                ipc_token="y"*40, log_dir=Path(folder))
            with patch.object(service, "runner_request",
                              return_value=(503, {"error":"pycharm_run_not_available"})):
                snapshot = service.status()
            self.assertFalse(snapshot["pycharm_run"])
            self.assertFalse(snapshot["running"])
            self.assertIsNone(snapshot["branch"])

    def test_catalog_prefers_runner_and_uses_controller_only_as_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            service = ControlService(Path(folder), owner="owner@example.com",
                origin="https://jade.example.ts.net", mobile_token="x"*40,
                ipc_token="y"*40, log_dir=Path(folder))
            payload = {"branches":["chantier/test","develop","main"],"source":"origin","error":None}
            with patch.object(service, "runner_request", return_value=(200, payload)) as ipc, \
                 patch("src.jade_runtime.remote_control.branch_catalog") as fallback:
                self.assertEqual(service.branches(), {**payload, "via":"pycharm"})
                ipc.assert_called_once_with("branches")
                fallback.assert_not_called()
            with patch.object(service, "runner_request", return_value=(404, {})), \
                 patch("src.jade_runtime.remote_control.branch_catalog", return_value=payload) as fallback:
                self.assertEqual(service.branches(), {**payload, "via":"controller"})
                fallback.assert_called_once_with(service.repo)

    def test_http_branch_selection_keeps_owner_token_and_origin_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            service = ControlService(Path(folder), owner="owner@example.com",
                origin="https://jade.example.ts.net", mobile_token="x"*40,
                ipc_token="y"*40, log_dir=Path(folder))
            service.port = 0
            server = service.server()
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            self.addCleanup(server.server_close)
            self.addCleanup(worker.join, 5)
            self.addCleanup(server.shutdown)
            port = server.server_address[1]
            headers = {"Tailscale-User-Login":"owner@example.com",
                       "Authorization":"Bearer " + "x"*40,
                       "Origin":"https://jade.example.ts.net",
                       "Content-Type":"application/json"}

            def request(method, path, body=None, override=None):
                connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
                try:
                    connection.request(method, "/control/api/" + path,
                        body=None if body is None else json.dumps(body),
                        headers={**headers, **(override or {})})
                    response = connection.getresponse()
                    return response.status, json.loads(response.read())
                finally:
                    connection.close()

            with patch.object(service, "branches",
                       return_value={"branches":["chantier/test", "develop"], "source":"origin"}) as branches, \
                 patch.object(service, "runner_request", return_value=(202, {"accepted": True})) as ipc:
                self.assertEqual(request("GET", "branches", override={"Authorization":"bad"})[0], 401)
                branches.assert_not_called()
                from src.jade_runtime.mobile_access import MobileAccess, otp
                service.devices = paired = MobileAccess(Path(folder), service.mobile_token, service.owner, service.origin)
                salt, _, recovery = paired.prepare()
                seed = paired.seed(salt)
                with patch("src.jade_runtime.mobile_access.time.time", return_value=29970):
                    paired.enroll(salt, recovery, otp(seed, 999))
                with patch("src.jade_runtime.mobile_access.time.time", return_value=30000):
                    _, data, _ = paired.exchange({"action": "unlock", "code": otp(seed, 1000), "remember": False}, {})
                    temporary = {"Authorization": "Bearer " + data["access"]}
                    self.assertEqual(request("GET", "branches", override=temporary)[0], 200)
                    paired.revoke()
                    self.assertEqual(request("GET", "branches", override=temporary)[0], 401)
                self.assertEqual(request("GET", "branches"), (200, {"branches":["chantier/test", "develop"], "source":"origin"}))
                self.assertEqual(request("POST", "update", {"confirm":True, "branch":"chantier/test"},
                                         {"Origin":"https://evil.example"})[0], 403)
                self.assertEqual(request("POST", "update", {"confirm":1, "branch":"chantier/test"})[0], 400)
                self.assertEqual(request("POST", "restart", {"confirm":True, "branch":"chantier/test"})[0], 400)
                ipc.assert_not_called()
                self.assertEqual(request("POST", "update", {"confirm":True, "branch":"chantier/test"})[0], 202)
                ipc.assert_called_once_with("update", "chantier/test")
                self.assertEqual(request("POST", "rollback", {"confirm":True, "branch":"main"})[0], 400)
                self.assertEqual(request("POST", "rollback", {"confirm":True})[0], 202)
                ipc.assert_called_with("rollback", None)

    def test_logs_are_bounded_and_not_arbitrary_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            service = ControlService(root, owner="owner@example.com",
                origin="https://jade.example.ts.net", mobile_token="x"*40,
                ipc_token="y"*40, log_dir=root)
            (root / "jade-pycharm-console.log").write_text(
                "INFO hello\nERROR failure\n", encoding="utf-8")
            self.assertIn("ERROR failure", service.logs())
            self.assertNotIn("password=", service.logs())


if __name__ == "__main__":
    unittest.main()
