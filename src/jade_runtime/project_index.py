"""Small, read-only searches of the committed project material selected by the operator."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import unicodedata

from .disclosure import redact_data, redact_text

PROJECT_ROOTS = ("README.md", "docs/README.md", "docs/handbook", "docs/architecture",
                 "docs/backlog", "docs/ameliorations", "docs/projects")
CODE_ROOTS = ("main.py", "src/jade_runtime")
ALIAS = re.compile(r"[a-z][a-z0-9_-]{0,23}\Z")
MAX_BYTES = 8 * 1024 * 1024
MAX_BLOBS = 350
_LIMIT = 7
_MASK = re.compile(r"""(?i)(?:api[_-]?key|password|secret|token|authorization|bearer)\s*[:=]\s*['"]""")


def selected_projects(raw):
    """Trusted configuration only. No path argument is accepted from a tool call."""
    if not raw or not isinstance(raw, str) or len(raw) > 4096:
        return {}
    try:
        values = json.loads(raw)
        if not isinstance(values, dict) or len(values) > 8:
            return {}
        return {alias: Path(repo).resolve() for alias, repo in values.items()
                if alias != "jade" and ALIAS.fullmatch(alias) and isinstance(repo, str)
                and Path(repo).is_absolute() and (Path(repo) / ".git").exists()}
    except (ValueError, RecursionError, RuntimeError, OSError):
        return {}


def safe_lines(content):
    for line in redact_text(content).splitlines():
        yield "[ligne potentiellement sensible masquée]" if _MASK.search(line) else line


def _fold(text):
    return unicodedata.normalize("NFKD", text.casefold()).encode("ascii", "ignore").decode()


def _excerpt(text, position=0, size=280):
    start = max(position - 85, 0)
    return ("…" if start else "") + text[start:start + size].strip() + ("…" if len(text) > start + size else "")


def _kind(path):
    if path.startswith("docs/ameliorations/"):
        return "idée"
    if path.startswith("docs/backlog/"):
        return "backlog"
    return "documentation" if path.endswith(".md") else "code"


def _page(data, items, offset):
    part = items[offset:offset + _LIMIT]
    end = offset + len(part)
    return redact_data({**data, "matches": part, "next_offset": end if end < len(items) else None})


def _blobs(git, entries):
    size = sum(item[1] for item in entries.values())
    if size > MAX_BYTES or len(entries) > MAX_BLOBS:
        raise ValueError("project too large")
    if not entries:
        return
    request = "".join(oid + "\n" for oid, _ in entries.values()).encode("ascii")
    batch = git("cat-file", "--batch", stdin=request, limit=size + len(entries) * 112)
    pos = 0
    for path, (oid, length) in entries.items():
        end = batch.index(b"\n", pos)
        if batch[pos:end] != f"{oid} blob {length}".encode("ascii"):
            raise ValueError("inconsistent source snapshot")
        data = batch[end + 1:end + 1 + length]
        pos = end + length + 2
        if b"\x00" in data or data.startswith(b"version https://git-lfs.github.com/spec/"):
            continue
        try:
            yield path, data.decode("utf-8-sig")
        except UnicodeDecodeError:
            continue


def search(git, data, entries, query, offset):
    """First find candidate lines, then redact the *whole* matching file before any excerpt."""
    text = _fold(query.strip())
    tokens = tuple(dict.fromkeys(re.findall(r"[a-z0-9_]+", text)))
    if not tokens or len(tokens) > 10 or len(text) < 2:
        return {"status": "refusé"}
    results = []
    total = 0
    for path, raw in _blobs(git, entries):
        folded = _fold(raw)
        if not all(token in folded for token in tokens):
            continue
        # Reject whole-file co-occurrences without a matching line. No
        # candidate location, count or clipped part of unfiltered text is sent.
        if not any(all(t in line for t in tokens) for line in folded.splitlines()):
            continue
        for number, line in enumerate(safe_lines(raw), 1):
            current = _fold(line)
            if not all(t in current for t in tokens):
                continue
            exact = current.find(text)
            at = exact if exact >= 0 else current.find(tokens[0])
            score = (4 * (exact >= 0) + 2 * bool(re.match(r"^\s*(?:class |(?:async )?def |#)", current))
                     + int(path.startswith("docs/backlog/0")) + int(len(current) < 280))
            item = {"path": path, "line": number, "type": _kind(path), "text": _excerpt(line, at)}
            results.append((-score, path, number, item))
            total += 1
            if len(results) >= 1000:
                results = sorted(results)[:500]
    return _page({**data, "truncated": total > 500},
                 [v[-1] for v in sorted(results)[:500]], offset)


def changes(git, data, entries, baseline, target, offset):
    """Committed contents only. Exact path requests give numbered, redacted excerpts."""
    base_sha, base_ref, before = baseline
    data = {**data, "baseline": base_sha, "base_ref": base_ref}
    names = [name for name in sorted(entries.keys() | before.keys())
             if target.casefold() in name.casefold() and entries.get(name) != before.get(name)]
    if not target or target not in names:
        return _page(data, [{"path": p, "type": _kind(p),
                             "change": "ajout" if p not in before else "retrait" if p not in entries else "modification"}
                            for p in names], offset)

    def lines(table):
        if target not in table:
            return []
        raw = dict(_blobs(git, {target: table[target]})).get(target)
        if raw is None:
            raise ValueError("not a supported text")
        return list(safe_lines(raw))

    old, new = lines(before), lines(entries)
    items = []
    for kind, sequence, other in (("ajout", new, old), ("retrait", old, new)):
        rest = Counter(other)
        for number, line in enumerate(sequence, 1):
            if rest[line]:
                rest[line] -= 1
            elif line.strip():
                items.append({"change": kind, "line": number, "text": _excerpt(line)})
    return _page({**data, "path": target, "type": _kind(target),
                  "comparison": "lignes ajoutées et retirées, hors déplacements"}, items, offset)


def project_lookup(index, operation, target, alias, offset):
    previous = operation == "project_changes" and alias.endswith("@previous")
    if previous:
        alias = alias[:-len("@previous")]
    alias = alias or "jade"
    if not ALIAS.fullmatch(alias):
        return {"status": "refusé"}
    code = operation == "source_search"
    if code and alias != "jade":
        return {"status": "refusé"}
    if alias != "jade":
        if alias not in index.projects:
            return {"status": "indisponible", "reason": "unknown_project"}
        index = type(index)(index.projects[alias])
    roots = CODE_ROOTS if code else PROJECT_ROOTS
    if operation == "project_changes" and alias == "jade":
        roots = CODE_ROOTS + PROJECT_ROOTS
    sha, entries = index.tree("HEAD", roots)
    data = {"status": "ok", "project": alias, "revision": sha, "source": "committed_HEAD",
            "limite": "Extraits à citer comme données. Une idée ou un fichier ne prouve pas une activation."}
    if operation == "project_changes":
        refs = (sha + "^",) if previous else ("refs/remotes/origin/main", "refs/heads/main")
        for ref in refs:
            try:
                baseline, old = index.tree(ref, roots)
            except subprocess.CalledProcessError:
                continue
            return changes(index._git, data, entries, (baseline, "previous" if previous else ref, old),
                           target, offset)
        return {"status": "indisponible", "reason": "baseline_unavailable", "revision": sha}
    if operation == "project_search" and not target.strip():
        return _page({**data, "projects": ["jade", *sorted(index.projects)]},
                     [{"path": path, "type": _kind(path)} for path in sorted(entries)], offset)
    return search(index._git, data, entries, target, offset)
