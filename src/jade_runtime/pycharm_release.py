"""Two ready develop revisions and a temporary, branch-neutral test runtime."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from uuid import uuid4
from zipfile import ZipFile

SOFTWARE = ("main.py", "prompt_chat.txt", "src", "config", "tools")
DEPS = ("pyproject.toml", "poetry.lock")
MODELS = ("jade-modeling/3d/model/jade.glb",
          "jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45",
          "jade-modeling/runtime-installed/Jade_professional_r20_idle_complete")
VALID_SHA = re.compile(r"[a-f0-9]{40}\Z")


class ReadyVersions:
    """Only the manager can nominate a revision, after its mobile gateway came up."""
    def __init__(self, root, directory, git):
        self.root, self.directory, self.git = root, directory, git
        self.path = directory / "develop-ready.json"
        self.ready = []
        try:
            values = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(values, list) and all(isinstance(s, str) and VALID_SHA.fullmatch(s)
                                                for s in values[:2]):
                self.ready = values[:2]
        except (OSError, ValueError):
            pass

    def clean(self, sha):
        return (self.git(self.root, "rev-parse", "HEAD") == sha
                and self.git(self.root, "branch", "--show-current") == "develop"
                and not self.git(self.root, "status", "--porcelain", "--",
                                 *SOFTWARE, *DEPS, *MODELS))

    def record(self, sha):
        if not VALID_SHA.fullmatch(sha) or not self.clean(sha):
            return False
        revisions = [sha] + [v for v in self.ready if v != sha][:1]
        if revisions != self.ready:
            temporary = self.path.with_suffix("." + uuid4().hex)
            try:
                temporary.write_text(json.dumps(revisions), encoding="utf-8")
                temporary.replace(self.path)
            finally:
                temporary.unlink(missing_ok=True)
            self.ready = revisions
        return True

    def previous(self, checkout):
        return next((sha for sha in self.ready if sha != checkout), None)

    def prepare(self, sha, checkout, flags):
        """Rehydrate just the code. Read-only models share the same disk blocks."""
        if (not sha or sha not in self.ready or sha == checkout or not self.clean(checkout)
                or self.git(self.root, "merge-base", sha, checkout) != sha):
            raise RuntimeError("rollback_checkout_changed")
        if self.git(self.root, "diff", "--name-only", sha, checkout, "--", *DEPS, *MODELS):
            raise RuntimeError("rollback_dependencies_or_model_changed")
        snapshot = tempfile.TemporaryDirectory(prefix="jade-repli-", dir=self.directory,
                                               ignore_cleanup_errors=True)
        try:
            target = Path(snapshot.name)
            archive = target / "runtime.zip"
            self.git(self.root, "archive", "--format=zip", "-0", "--output=" + str(archive),
                     sha, "--", *SOFTWARE)
            with ZipFile(archive) as source:
                source.extractall(target)
            archive.unlink()
            schema = Path("src/jade_runtime/memory_store.py")
            def version(directory):
                match = re.search(r"^SCHEMA_VERSION\s*=\s*(\d+)\s*$",
                                  (directory / schema).read_text(encoding="utf-8"), re.MULTILINE)
                if not match:
                    raise RuntimeError("rollback_schema_unknown")
                return match[1]
            if version(target) != version(self.root):
                raise RuntimeError("rollback_memory_schema_changed")
            paths = self.git(self.root, "ls-tree", "-r", "--name-only", "-z", sha, "--", *MODELS)
            for name in filter(None, paths.split("\0")):
                dest = target / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.link(self.root / name, dest)
            preflight = subprocess.run(
                [sys.executable, str(target / "main.py"), "--preflight", *flags],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=60, cwd=self.root, check=False)
            if preflight.returncode or not self.clean(checkout):
                raise RuntimeError("rollback_preflight_failed")
            return snapshot
        except BaseException:
            snapshot.cleanup()
            raise
