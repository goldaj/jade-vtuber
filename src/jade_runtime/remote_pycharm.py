"""PyCharm Run-owned Jade process manager.

The Run configuration stays open while the child runtime is restarted.  This is
NOT a second background Jade installation: only PyCharm launches the child.
The separate, hidden Windows control service speaks to this localhost endpoint.
"""
from __future__ import annotations

from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ctypes
from ctypes import wintypes
import hmac
import json
import logging
from logging.handlers import RotatingFileHandler
import os
import re
from pathlib import Path
from queue import Empty, Queue
import subprocess
import socket
import sys
import threading
import time
from uuid import uuid4

from src.jade_runtime.session_logging import redact
from src.jade_runtime.pycharm_release import ReadyVersions

LOG = logging.getLogger("jade.pycharm.remote")
FLAGS = ("--live", "--voice", "--discord", "--discord-voice", "--avatar", "--mobile")
FLAGS_ALLOWED = frozenset(("--live", "--voice", "--mic", "--twitch", "--discord",
                          "--vts", "--http", "--discord-voice", "--avatar",
                          "--mobile", "--all-channels"))


class GitRefusal(RuntimeError):
    """Git operation refused without changing the working tree."""


def git(root: Path, *args: str, timeout: int = 90) -> str:
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never")
    code = "git_" + args[0].replace("-", "_")
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args], env=env, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise GitRefusal(code + "_timeout") from None
    except OSError:
        raise GitRefusal(code + "_unavailable") from None
    if result.returncode:
        # Never expose credential-bearing remote URLs or raw command arguments.
        detail = re.sub(r"https?://[^\s'\"<>]+", "[URL distante]", result.stderr or "")
        detail = redact(detail).strip()[-1800:]
        raise GitRefusal(code + "_failed" + (": " + detail if detail else ""))
    return result.stdout.strip()


def validate_branch(root: Path, branch: str) -> str:
    """Only literal, valid branch names; no revision expressions or options."""
    if (not isinstance(branch, str) or not branch or len(branch) > 1024
            or branch.startswith("-") or branch in ("HEAD", "@")
            or any(ord(char) < 32 or ord(char) == 127 for char in branch)):
        raise GitRefusal("invalid_branch")
    try:
        branch.encode("utf-8")
    except UnicodeError:
        raise GitRefusal("invalid_branch") from None
    git(root, "check-ref-format", "refs/heads/" + branch)
    return branch


def remote_branches(root: Path) -> list[str]:
    """Read advertised heads without modifying the checkout or fetching objects."""
    lines = git(root, "ls-remote", "--heads", "origin", timeout=15).splitlines()
    prefix = "refs/heads/"
    names = set()
    for line in lines:
        _, separator, ref = line.partition("\t")
        if separator and ref.startswith(prefix):
            names.add(ref[len(prefix):])
    return sorted(names)


def branch_catalog(root: Path) -> dict:
    """Prefer live origin heads; if unreachable, label local tracking refs as stale."""
    try:
        return {"branches": remote_branches(root), "source": "origin", "error": None}
    except GitRefusal as exc:
        # Keep the error classification only (never raw Git stderr or URLs).
        error = str(exc).split(":", 1)[0]
    try:
        prefix = "refs/remotes/origin/"
        refs = git(root, "for-each-ref", "--format=%(refname)%09%(symref)", prefix).splitlines()
        names = set()
        for line in refs:
            ref, _, symbolic = line.partition("\t")
            if ref.startswith(prefix) and not symbolic and ref != prefix + "HEAD":
                names.add(ref[len(prefix):])
        return {"branches": sorted(names), "source": "tracking_refs", "error": error}
    except GitRefusal:
        return {"branches": [], "source": "unavailable", "error": error}


def local_branch_sha(root: Path, branch: str) -> str | None:
    refs = git(root, "for-each-ref", "--format=%(refname)", "refs/heads/").splitlines()
    ref = "refs/heads/" + branch
    return git(root, "rev-parse", ref) if ref in refs else None


def require_clean_switch(root: Path) -> None:
    if git(root, "status", "--porcelain", "--untracked-files=normal"):
        raise GitRefusal("branch_switch_requires_clean_checkout")


@dataclass(frozen=True)
class BranchUpdate:
    source: str
    before: str
    branch: str
    local_target: str | None
    target: str


def plan_branch_update(root: Path, branch: str | None = None) -> BranchUpdate:
    """Fetch before stopping Jade; never merge different branches or discard work."""
    source = git(root, "branch", "--show-current")
    if not source:
        raise GitRefusal("detached_head")
    branch = validate_branch(root, source if branch is None else branch)
    before = git(root, "rev-parse", "HEAD")
    if branch != source:
        require_clean_switch(root)
    remote_ref = "refs/remotes/origin/" + branch
    git(root, "fetch", "origin", "+refs/heads/" + branch + ":" + remote_ref, timeout=180)
    target = git(root, "rev-parse", remote_ref)
    local_target = before if branch == source else local_branch_sha(root, branch)
    if local_target is not None:
        result = subprocess.run(
            ["git", "-C", str(root), "merge-base", "--is-ancestor", local_target, target],
            capture_output=True, timeout=20, check=False)
        if result.returncode:
            raise GitRefusal("branch_not_fast_forward")
    return BranchUpdate(source, before, branch, local_target, target)


def apply_branch_update(root: Path, plan: BranchUpdate) -> None:
    """Pin the inspected refs; use Git overwrite checks, without reset or stash."""
    if (git(root, "branch", "--show-current") != plan.source
            or git(root, "rev-parse", "HEAD") != plan.before):
        raise GitRefusal("checkout_changed_before_update")
    if plan.branch != plan.source:
        require_clean_switch(root)
        if local_branch_sha(root, plan.branch) != plan.local_target:
            raise GitRefusal("target_branch_changed_before_update")
        if plan.local_target is None:
            remote_ref = "refs/remotes/origin/" + plan.branch
            if git(root, "rev-parse", remote_ref) != plan.target:
                raise GitRefusal("remote_branch_changed_before_update")
            git(root, "switch", "--no-overwrite-ignore", "-c", plan.branch,
                "--track", remote_ref, timeout=180)
        else:
            git(root, "switch", "--no-guess", "--no-overwrite-ignore", "--",
                plan.branch, timeout=180)
    current = git(root, "rev-parse", "HEAD")
    if current != plan.target:
        git(root, "merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore",
            plan.target, timeout=180)
    if (git(root, "branch", "--show-current") != plan.branch
            or git(root, "rev-parse", "HEAD") != plan.target):
        raise GitRefusal("branch_commit_mismatch")


class _WindowsJob:
    """Kill child processes if PyCharm forcibly terminates the parent Run."""
    def __init__(self):
        self.handle = None
        if os.name != "nt":
            return
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        class BasicLimits(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]
        class IoCounters(ctypes.Structure):
            _fields_ = [(name, ctypes.c_uint64) for name in
                        ("ReadOperationCount", "WriteOperationCount",
                         "OtherOperationCount", "ReadTransferCount",
                         "WriteTransferCount", "OtherTransferCount")]
        class ExtendedLimits(ctypes.Structure):
            _fields_ = [("BasicLimitInformation", BasicLimits),
                        ("IoInfo", IoCounters),
                        ("ProcessMemoryLimit", ctypes.c_size_t),
                        ("JobMemoryLimit", ctypes.c_size_t),
                        ("PeakProcessMemoryUsed", ctypes.c_size_t),
                        ("PeakJobMemoryUsed", ctypes.c_size_t)]
        kernel.CreateJobObjectW.restype = wintypes.HANDLE
        kernel.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
        kernel.SetInformationJobObject.argtypes = (
            wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
        kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        handle = kernel.CreateJobObjectW(None, None)
        if not handle:
            raise OSError("cannot_create_windows_job")
        limits = ExtendedLimits()
        limits.BasicLimitInformation.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
        if not kernel.SetInformationJobObject(
                handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            kernel.CloseHandle(handle)
            raise OSError("cannot_set_windows_job_limits")
        self.kernel, self.handle = kernel, handle

    def assign(self, child: subprocess.Popen) -> None:
        if self.handle is not None and not self.kernel.AssignProcessToJobObject(
                self.handle, wintypes.HANDLE(child._handle)):
            child.kill()
            child.wait(timeout=5)
            raise OSError("cannot_attach_jade_to_pycharm_job")

    def close(self) -> None:
        if self.handle is not None:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


class PycharmManager:
    def __init__(self, root: Path, token: str, *, port: int = 8772,
                 log_dir: Path | None = None, flags: tuple[str, ...] | None = None):
        if flags is not None and (not isinstance(flags, tuple) or
                                  any(flag not in FLAGS_ALLOWED for flag in flags)):
            raise ValueError("invalid Jade launch flags")
        self.flags = FLAGS if flags is None else flags
        if not 32 <= len(token) <= 256:
            raise ValueError("JADE_DEPLOY_SUPERVISOR_TOKEN must be 32-256 chars")
        self.root = root.resolve()
        self.token, self.port = token, port
        self.log_dir = Path(log_dir or self.root / "logs").resolve()
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.log_dir / "jade-pycharm-console.log"
        self.child: subprocess.Popen | None = None
        self.stop_file: Path | None = None
        self.job = _WindowsJob()
        self.commands: Queue[tuple[str, str | None]] = Queue(maxsize=1)
        self.lock = threading.Lock()
        self.state = {"phase": "idle", "error": None, "sha": None,
                      "branch": None, "pid": None, "target_sha": None, "target_branch": None,
                      "last_operation": None, "result": None}
        self.dependencies_pending = False
        self.releases = ReadyVersions(self.root, self.log_dir, git)
        self.snapshot = None
        self.file_handler = RotatingFileHandler(
            self.log_path, maxBytes=5_000_000, backupCount=2, encoding="utf-8")
        self.file_handler.setFormatter(logging.Formatter("%(message)s"))
        self.server: ThreadingHTTPServer | None = None

    def status(self) -> dict:
        with self.lock:
            state = dict(self.state)
        state["running"] = self.child is not None and self.child.poll() is None
        state["pycharm_run"] = True
        state["runner_branch_api"] = 2
        return state

    def request(self, operation: str, branch: str | None = None) -> bool:
        if (operation not in ("restart", "update", "rollback")
                or (branch is not None and (operation != "update"
                    or not isinstance(branch, str) or not 1 <= len(branch) <= 1024))):
            return False
        with self.lock:
            if operation == "rollback" and not self.state.get("rollback_sha"):
                return False
            if self.state["phase"] != "idle" or not self.commands.empty():
                return False
            # Failed children can be restarted using the same Run configuration.
            self.state.update(phase="queued", error=None, result=None,
                              last_operation=operation)
            if operation == "update":
                self.state.update(target_sha=None, target_branch=branch)
            self.commands.put_nowait((operation, branch))
        return True

    def _control_log(self, message: str, *, error: bool = False) -> None:
        line = "[Jade Control] " + ("ERROR " if error else "") + redact(message)
        print(line, flush=True)
        record = logging.LogRecord("jade.pycharm.console", logging.ERROR if error else logging.INFO,
                                   "", 0, line, (), None)
        with self.lock:
            self.file_handler.handle(record)

    def _tee(self, process: subprocess.Popen) -> None:
        if process.stdout is None:
            return
        for line in process.stdout:
            try:
                sys.stdout.write(line)
                sys.stdout.flush()
            except (OSError, UnicodeError):
                pass
            record = logging.LogRecord("jade.pycharm.console", logging.INFO, "",
                                       0, redact(line.rstrip("\r\n")), (), None)
            with self.lock:
                self.file_handler.handle(record)
        process.stdout.close()

    def _start_child(self, snapshot=None, revision=None) -> None:
        if self.snapshot:
            self.snapshot.cleanup()
        self.snapshot = snapshot
        source = self.root if snapshot is None else Path(snapshot.name)
        checkout = git(self.root, "rev-parse", "HEAD")
        branch = git(self.root, "branch", "--show-current")
        self.stop_file = self.log_dir / ("runner-stop-" + uuid4().hex + ".flag")
        env = dict(os.environ)
        env["JADE_RUNNER_STOP_FILE"] = str(self.stop_file)
        env["PYTHONUNBUFFERED"] = "1"
        child = subprocess.Popen(
            [sys.executable, "-u", str(source / "main.py"), *self.flags],
            cwd=str(self.root), env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        try:
            self.job.assign(child)
        except Exception:
            if child.stdout:
                child.stdout.close()
            raise
        self.child = child
        threading.Thread(target=self._tee, args=(child,), daemon=True,
                         name="jade-pycharm-console-tee").start()
        with self.lock:
            self.state.update(error=None, pid=child.pid,
                              sha=revision or checkout, branch=branch, checkout_sha=checkout,
                              rollback_sha=None, fallback=bool(snapshot), ready=False)
        print("[Jade Control] Moteur lancé dans cette session PyCharm Run.", flush=True)

    def _stop_child(self) -> None:
        child = self.child
        if child is None or child.poll() is not None:
            return
        if self.stop_file:
            self.stop_file.touch(exist_ok=True)
        try:
            child.wait(timeout=20)
        except subprocess.TimeoutExpired:
            print("[Jade Control] Arrêt gracieux expiré, arrêt forcé.", flush=True)
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=10, check=False)
            if child.poll() is None:
                child.kill()
            child.wait(timeout=5)
        finally:
            if self.stop_file:
                self.stop_file.unlink(missing_ok=True)
        self.child = None

    def _wait_ready(self, timeout: float = 55.0) -> None:
        """Do not report success until the existing mobile gateway is listening."""
        port = int(os.environ.get("JADE_MOBILE_PORT", "8766"))
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            if self.child is None or self.child.poll() is not None:
                raise RuntimeError("jade_exited_on_start")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.4):
                    return
            except OSError:
                time.sleep(0.4)
        raise RuntimeError("jade_mobile_gateway_not_ready")

    def _confirm(self) -> None:
        self._wait_ready()
        current = self.status()
        previous = None
        if current["branch"] == "develop" and not current["fallback"]:
            try:
                if self.releases.record(current["sha"]):
                    previous = self.releases.previous(current["sha"])
            except (OSError, GitRefusal):
                self._control_log("Historique des versions indisponible.", error=True)
        with self.lock:
            self.state.update(ready=True, rollback_sha=previous)

    def _restore(self, snapshot, revision) -> None:
        self._start_child(snapshot, revision)
        self._confirm()
        self._control_log("Version de repli active sur develop " + revision[:12])

    def _restart(self, operation: str, branch: str | None = None) -> None:
        with self.lock:
            self.state["phase"] = "checking"
            self.state["error"] = None
        plan = None
        stopped = False
        repli = None
        original = self.status()
        try:
            changed_dependencies = self.dependencies_pending
            if operation == "rollback":
                if self.dependencies_pending or not original.get("rollback_sha"):
                    raise RuntimeError("no_compatible_rollback")
                repli = self.releases.prepare(original["rollback_sha"], original["checkout_sha"], self.flags)
            if operation == "restart" and changed_dependencies:
                raise RuntimeError("update_required_to_sync_dependencies")
            if operation == "update":
                plan = plan_branch_update(self.root, branch)
                with self.lock:
                    self.state.update(target_sha=plan.target, target_branch=plan.branch)
                self._control_log("Git " + plan.source + " " + plan.before[:12]
                                  + " / " + plan.branch + " " + plan.target[:12])
                if plan.before != plan.target:
                    changed_dependencies = changed_dependencies or bool(git(
                        self.root, "diff", "--name-only", plan.before, plan.target, "--",
                        "pyproject.toml", "poetry.lock"))
            with self.lock:
                self.state["phase"] = "stopping"
            self._stop_child()
            stopped = True
            if operation == "rollback":
                with self.lock:
                    self.state["phase"] = "starting"
                self._restore(repli, original["rollback_sha"])
                with self.lock:
                    self.state.update(result="rolled_back", target_sha=None, target_branch=None)
                return
            if operation == "update":
                with self.lock:
                    self.state["phase"] = "updating"
                apply_branch_update(self.root, plan)
                self.dependencies_pending = changed_dependencies
                # Retry LFS even when a previous update advanced HEAD before failing.
                git(self.root, "lfs", "pull", timeout=180)
                if changed_dependencies:
                    self._control_log("Dépendances modifiées : synchronisation Poetry.")
                    if sys.prefix == sys.base_prefix:
                        raise RuntimeError("pycharm_python_virtualenv_required")
                    # Poetry must update the exact venv used by the PyCharm Run parent.
                    poetry_env = dict(os.environ)
                    poetry_env["VIRTUAL_ENV"] = sys.prefix
                    install = subprocess.run(
                        ["poetry", "sync", "--only", "main", "-E", "all", "--no-interaction"],
                        cwd=str(self.root), env=poetry_env, stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace",
                        timeout=600, check=False)
                    if install.returncode:
                        self._control_log("Poetry : " +
                                          redact((install.stdout or "")[-1800:]), error=True)
                        raise RuntimeError("poetry_sync_failed")
                    self.dependencies_pending = False
            with self.lock:
                self.state["phase"] = "starting"
            self._start_child()
            self._confirm()
            if plan is not None:
                actual = self.status()
                if actual["sha"] != plan.target or actual["branch"] != plan.branch:
                    raise GitRefusal("branch_commit_mismatch")
                outcome = ("switched" if plan.source != plan.branch else
                           "already_current" if plan.before == plan.target else "updated")
            else:
                outcome = "restarted"
            with self.lock:
                self.state["result"] = outcome
            self._control_log({
                "updated": "Mise à jour et redémarrage terminés.",
                "already_current": "Branche déjà à jour ; redémarrage terminé.",
                "switched": "Changement de branche et redémarrage terminés.",
                "restarted": "Redémarrage sans mise à jour terminé.",
            }[outcome])
        except Exception as exc:
            message = str(exc) if isinstance(exc, (GitRefusal, RuntimeError)) else type(exc).__name__
            self._control_log("Échec : " + message, error=True)
            # A failed fetch or preflight never interrupts a working child.
            result = "failed"
            if stopped and not self.dependencies_pending:
                try:
                    self._stop_child()
                    checkout = git(self.root, "rev-parse", "HEAD")
                    previous = original.get("sha")
                    if (operation != "rollback" and original.get("ready")
                            and original.get("branch") == "develop" and previous != checkout
                            and previous in self.releases.ready):
                        self._restore(self.releases.prepare(previous, checkout, self.flags), previous)
                        result = "recovered"
                    elif operation == "rollback" or checkout == original.get("sha"):
                        self._start_child()
                        self._confirm()
                except Exception as recovery_error:
                    self._control_log("Reprise impossible (" + type(recovery_error).__name__ + ").",
                                      error=True)
            with self.lock:
                self.state.update(error=message, result=result)
        finally:
            if repli and self.snapshot is not repli:
                repli.cleanup()
            with self.lock:
                self.state["phase"] = "idle"

    def _server(self) -> ThreadingHTTPServer:
        manager = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                if self.path not in ("/status", "/restart", "/update", "/rollback", "/branches"):
                    return self.reply(404, {"error": "not_found"})
                if not hmac.compare_digest(
                        self.headers.get("Authorization", ""),
                        "Bearer " + manager.token):
                    return self.reply(401, {"error": "unauthorized"})
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 2 <= size <= 8192:
                        return self.reply(400, {"error": "invalid_body"})
                    body = json.loads(self.rfile.read(size))
                    if not isinstance(body, dict) or (
                            body != {} and (self.path != "/update" or set(body) != {"branch"}
                            or not isinstance(body["branch"], str)
                            or not 1 <= len(body["branch"]) <= 1024)):
                        return self.reply(400, {"error": "invalid_body"})
                except (ValueError, OSError):
                    return self.reply(400, {"error": "invalid_body"})
                if self.path == "/status":
                    return self.reply(200, manager.status())
                if self.path == "/branches":
                    return self.reply(200, branch_catalog(manager.root))
                op = self.path.lstrip("/")
                accepted = manager.request(op, body.get("branch"))
                return self.reply(202 if accepted else 409, {"accepted": accepted})

            def reply(self, code, value):
                body = json.dumps(value, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        return ThreadingHTTPServer(("127.0.0.1", self.port), Handler)

    def run(self) -> None:
        try:
            self.server = self._server()
            threading.Thread(target=self.server.serve_forever, daemon=True,
                             name="jade-pycharm-control-ipc").start()
            with self.lock:
                self.state["phase"] = "starting"
            self._start_child()
            if "--mobile" in self.flags or "--all-channels" in self.flags:
                try:
                    self._confirm()
                except RuntimeError as exc:
                    with self.lock:
                        self.state["error"] = str(exc)
            with self.lock:
                self.state["phase"] = "idle"
            while True:
                try:
                    operation = self.commands.get(timeout=0.5)
                except Empty:
                    if self.child is not None and self.child.poll() is not None:
                        with self.lock:
                            self.state.update(pid=None, ready=False)
                            self.state["error"] = self.state["error"] or "jade_process_exited"
                        self.child = None
                    continue
                self._restart(*operation)
        finally:
            self._stop_child()
            if self.snapshot:
                self.snapshot.cleanup()
            if self.server:
                self.server.shutdown()
                self.server.server_close()
            self.file_handler.close()
            self.job.close()
