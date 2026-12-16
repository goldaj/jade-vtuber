"""Read-only, bounded view of the committed Jade source, not a shell tool."""
from __future__ import annotations

import ast
import os
import re
import subprocess
from pathlib import Path, PurePosixPath
from functools import lru_cache
from .disclosure import redact_data
from .project_index import CODE_ROOTS, PROJECT_ROOTS, project_lookup, safe_lines, selected_projects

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
            (path.startswith("src/jade_runtime/mobile_web/") and path.endswith(".js")) or
            (path.endswith(".md") and any(path == p or path.startswith(p + "/") for p in PROJECT_ROOTS)))


class SourceIndex:
    def __init__(self, root: Path, *, project_folders=""):
        self.root = Path(root).resolve()
        self.projects = selected_projects(project_folders)

    def _git(self, *args, stdin=None, limit=2_000_000):
        # Fixed argv, fixed repository, no shell, no model-supplied flags.
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0",
               "GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"}
        # Ignore inherited Git redirection/namespace variables. Never run
        # filters, diff helpers, hooks, or a revision supplied by a model.
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE"):
            env.pop(key, None)
        data = subprocess.run(["git", "--no-pager", "-C", str(self.root), *args],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              # Git must not inherit the console or the launcher's
                              # pipe while another thread is reading commands.
                              stdin=subprocess.DEVNULL if stdin is None else None,
                              env=env, input=stdin, check=True, timeout=4).stdout
        if len(data) > limit:
            raise ValueError("source index too large")
        return data

    def tree(self, ref, roots):
        sha = self._git("rev-parse", "--verify", ref + "^{commit}").decode("ascii").strip()
        if not re.fullmatch(r"[0-9a-f]{40,64}", sha):
            raise ValueError("invalid checkout revision")
        return sha, self._tree_for_commit(sha, roots)

    @lru_cache(maxsize=5)
    def _tree_for_commit(self, sha, roots):
        # Cache only metadata. HEAD is resolved at every call and blob contents
        # are filtered according to the current disclosure configuration.
        raw = self._git("ls-tree", "-r", "-z", "-l", sha, "--", *roots)
        entries = {}
        for record in raw.decode("utf-8").split("\0"):
            if not record:
                continue
            metadata, path = record.split("\t", 1)
            mode, kind, oid, size = metadata.split()
            if (mode in ("100644", "100755") and kind == "blob" and size.isdigit()
                    and int(size) <= _MAX_FILE and allowed_path(path)
                    and re.fullmatch(r"[0-9a-f]{40,64}", oid)):
                entries[path] = (oid, int(size))
        return entries

    def _snapshot(self):
        sha, entries = self.tree("HEAD", CODE_ROOTS + PROJECT_ROOTS)
        return sha, tuple(sorted(entries)[:_MAX_PATHS])

    def inventory_summary(self):
        """Bounded, committed-source inventory; no paths or file contents."""
        try:
            sha, paths = self._snapshot()
            return {"status": "ok", "revision": sha, "source": "committed_HEAD",
                    "allowlisted_paths": len(paths), "path_limit": _MAX_PATHS,
                    "possibly_truncated": len(paths) == _MAX_PATHS,
                    "python_files": sum(p.endswith(".py") for p in paths),
                    "documentation_files": sum(p.endswith(".md") for p in paths),
                    "limite": "Inventaire des fichiers autorisés, pas preuve d'activation."}
        except (OSError, ValueError, UnicodeError, subprocess.SubprocessError):
            return {"status": "indisponible", "reason": "committed_source_unavailable"}

    def query(self, operation, target="", offset=0, project=""):
        """One committed revision per lookup. Text returned is untrusted data."""
        if type(offset) is not int or not 0 <= offset < 10000:
            return {"status": "refusé"}
        try:
            if not isinstance(target, str) or len(target) > 180:
                return {"status": "refusé"}
            if not isinstance(project, str) or len(project) > 40:
                return {"status": "refusé"}
            if operation in ("source_search", "project_search", "project_changes"):
                return project_lookup(self, operation, target, project, offset)
            sha, paths = self._snapshot()
            base = {"status": "ok", "revision": sha, "source": "committed_HEAD",
                    "limite": "Le code versionné ne prouve pas l'activation d'un module."}
            if operation == "source_list":
                if target and (not isinstance(target, str) or len(target) > 80):
                    return {"status": "refusé"}
                selected = [p for p in paths if target.casefold() in p.casefold()]
                page = selected[offset:offset + 35]
                return redact_data({**base, "paths": page,
                        "next_offset": offset + len(page) if offset + len(page) < len(selected) else None})
            # Require an exact allowlisted blob, no global scans or shell escapes.
            if operation not in ("source_read", "source_symbols") or target not in paths:
                return {"status": "refusé"}
            content = self._git("cat-file", "blob", sha + ":" + target)
            if len(content) > _MAX_FILE:
                return {"status": "refusé"}
            decoded = content.decode("utf-8")
            if operation == "source_symbols":
                if not target.endswith(".py"):
                    return {"status": "refusé"}
                try:
                    parsed = ast.parse(decoded)
                except (SyntaxError, RecursionError):
                    return {"status": "indisponible", "reason": "source_parse_failed"}
                symbols = []
                for item in parsed.body:
                    if isinstance(item, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                        symbols.append({"name": item.name, "line": item.lineno,
                                        "kind": "class" if isinstance(item, ast.ClassDef) else "function"})
                        if isinstance(item, ast.ClassDef):
                            for method in item.body:
                                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                    symbols.append({"name": item.name + "." + method.name,
                                                    "line": method.lineno, "kind": "method"})
                    elif isinstance(item, (ast.Import, ast.ImportFrom)):
                        # Module names only: do not expose string constants or
                        # evaluate annotations, decorators or imports.
                        names = ([alias.name for alias in item.names] if isinstance(item, ast.Import)
                                 else ["." * item.level + (item.module or "")])
                        symbols.extend({"name": name, "line": item.lineno, "kind": "import"}
                                       for name in names if not _EXCLUDED.search(name))
                page = symbols[offset:offset + 35]
                end = offset + len(page)
                return redact_data({**base, "path": target, "symbols": page,
                        "next_offset": end if end < len(symbols) else None})
            # Filter before paging so a PEM cannot straddle pages.
            lines = list(safe_lines(decoded))
            page = []
            remaining = 3500
            for n, line in enumerate(lines[offset:offset + 35], offset + 1):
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
