"""Read-only, bounded view of the committed Jade source, not a shell tool."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path, PurePosixPath

_MAX_FILE = 256_000
_MAX_PATHS = 300
# Only source and authored technical documentation; never .env, private
# configuration, logs, attachments, assets, memory or arbitrary Git objects.
_EXCLUDED = re.compile(r"(?:secret|private|credential|token|auth|billing|spend|backup|\.env)", re.I)


def allowed_path(path: str) -> bool:
    if not isinstance(path, str) or len(path) > 180 or not re.fullmatch(r"[A-Za-z0-9_./-]+", path):
        return False
    parts = PurePosixPath(path).parts
    if not parts or path != "/".join(parts) or any(p in (".", "..") or p.startswith(".") for p in parts):
        return False
    if _EXCLUDED.search(path):
        return False
    return (path == "main.py" or
            (path.startswith("src/jade_runtime/") and path.endswith(".py")) or
            (path.startswith(("docs/architecture/", "docs/handbook/")) and path.endswith(".md")))


class SourceIndex:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()

    def _git(self, *args):
        # Fixed argv, fixed repository, no shell, no model-supplied flags.
        data = subprocess.run(["git", "-C", str(self.root), *args],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              check=True, timeout=4).stdout
        if len(data) > 2_000_000:
            raise ValueError("source index too large")
        return data

    def _snapshot(self):
        sha = self._git("rev-parse", "--verify", "HEAD").decode("ascii").strip()
        if not re.fullmatch(r"[0-9a-f]{40,64}", sha):
            raise ValueError("invalid checkout revision")
        raw = self._git("ls-tree", "-r", "-z", "-l", sha, "--", "main.py",
                        "src/jade_runtime", "docs/architecture", "docs/handbook")
        paths = []
        for record in raw.decode("utf-8").split("\0"):
            if not record:
                continue
            metadata, path = record.split("\t", 1)
            mode, kind, _oid, size = metadata.split()
            if (mode in ("100644", "100755") and kind == "blob" and size.isdigit()
                    and int(size) <= _MAX_FILE and allowed_path(path)):
                paths.append(path)
        return sha, tuple(sorted(paths)[:_MAX_PATHS])

    def query(self, operation, target="", offset=0):
        """One committed revision per lookup. Text returned is untrusted data."""
        if type(offset) is not int or not 0 <= offset < 10000:
            return {"status": "refusé"}
        try:
            sha, paths = self._snapshot()
            base = {"status": "ok", "revision": sha, "source": "committed_HEAD",
                    "limite": "Le code versionné ne prouve pas l'activation d'un module."}
            if operation == "source_list":
                if target and (not isinstance(target, str) or len(target) > 80):
                    return {"status": "refusé"}
                selected = [p for p in paths if target.casefold() in p.casefold()]
                page = selected[offset:offset + 35]
                return {**base, "paths": page,
                        "next_offset": offset + len(page) if offset + len(page) < len(selected) else None}
            # Require an exact allowlisted blob, no global scans or shell escapes.
            if operation != "source_read" or target not in paths:
                return {"status": "refusé"}
            content = self._git("show", sha + ":" + target)
            if len(content) > _MAX_FILE:
                return {"status": "refusé"}
            lines = content.decode("utf-8").splitlines()
            page = []
            remaining = 3500
            for n, line in enumerate(lines[offset:offset + 35], offset + 1):
                # Conservative secondary filter for accidental credential literals.
                if re.search(r"(?i)(?:api[_-]?key|password|secret|token|authorization|bearer)\s*[:=]\s*['\"]", line):
                    line = "[ligne potentiellement sensible masquée]"
                line = line[:400]
                if len(line) > remaining:
                    break
                page.append({"line": n, "text": line})
                remaining -= len(line)
            end = offset + len(page)
            return {**base, "path": target, "lines": page,
                    "next_offset": end if end < len(lines) and page else None}
        except (OSError, ValueError, UnicodeError, subprocess.SubprocessError):
            return {"status": "indisponible", "reason": "committed_source_unavailable"}
