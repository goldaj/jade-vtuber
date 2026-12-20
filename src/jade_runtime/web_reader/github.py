"""Read public GitHub data without a checkout, API key, Git commands or code execution."""
from __future__ import annotations

import json
import re
from urllib.parse import quote, urlencode

from ..disclosure import redact_text
from .extract import Document, MAX_CHARS
from .transport import ReadError

JADE = "goldaj/jade-vtuber"
_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}\Z")
_SHA = re.compile(r"[a-f0-9]{40}\Z")
_REF = re.compile(r"[a-zA-Z0-9._/-]{1,200}\Z")


def _ref(value):
    if (not _REF.fullmatch(value) or value.startswith(("-", "/", "."))
            or "//" in value or ".." in value or value.endswith(("/", "."))):
        raise ReadError("Révision Git invalide.")
    return value


def _sha(value):
    if not isinstance(value, str) or not _SHA.fullmatch(value):
        raise ReadError("Impossible de confirmer la révision Git.")
    return value


def _under(candidate, path):
    return not path or candidate == path or candidate.startswith(path + "/")


def _patch(files, path, doc):
    lines = []
    missing = 0
    for change in files:
        name = change["filename"]
        if not _under(name, path):
            continue
        lines.append(f'{name} ({change["status"]}, +{change["additions"]}, -{change["deletions"]})')
        if change.get("patch"):
            lines.append(change["patch"])
        else:
            missing += 1
    if missing:
        doc.gaps.append(f"{missing} différence(s) non fournies par GitHub.")
    if not lines:
        doc.gaps.append("Aucun changement livré pour le chemin demandé.")
    return "\n".join(lines)


def repository(fetch, *, repo, action, revision, path, base):
    """No personal GitHub identity. Resolve branches once, including PR comparisons."""
    repo = repo.removeprefix("https://github.com/").rstrip("/").removesuffix(".git")
    if repo.lower() == "jade":
        repo = JADE.split("/")[0] if action == "repos" else JADE
    if action == "repos":
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}", repo):
            raise ReadError("Indique uniquement le nom public du compte GitHub.")
        api = f"https://api.github.com/users/{repo}"
    elif _REPO.fullmatch(repo) and repo.split("/")[1] not in (".", ".."):
        api = f"https://api.github.com/repos/{repo}"
    else:
        raise ReadError("Précise un dépôt public sous la forme propriétaire/dépôt.")
    path = path.strip("/")
    if path and ("\\" in path or any(p in (".", "..", "") for p in path.split("/"))
                 or any(ord(c) < 32 for c in path)):
        raise ReadError("Chemin de dépôt invalide.")
    origin = "https://github.com/" + repo

    def request(endpoint, **params):
        url = api + "/" + endpoint
        if params:
            url += "?" + urlencode(params)
        resource = fetch(url, accept="application/vnd.github+json", timeout=7)
        data = json.loads(resource.data)
        if not isinstance(data, (list, dict)) or (isinstance(data, dict) and data.get("message")):
            raise ReadError("Réponse GitHub non exploitable.")
        return data

    def resolve(ref):
        records = request("commits", sha=_ref(ref), per_page=1)
        if not records:
            raise ReadError("Révision Git introuvable.")
        item = records[0]
        return _sha(item["sha"]), _sha(item["commit"]["tree"]["sha"])

    doc = Document(origin, repo, "", kind="GitHub", extra={"dépôt": repo})
    revision = revision or ("develop" if repo.lower() == JADE else "HEAD")
    if action == "repos":
        items = request("repos", per_page=100, sort="pushed")
        doc.text = "\n".join(f'{r["full_name"]} · {r["default_branch"]} · {r.get("description") or ""}'
                             for r in items)
        if len(items) == 100:
            doc.gaps.append("100 dépôts publics les plus récemment mis à jour.")
        return doc.clean()
    if action == "pull":
        if not re.fullmatch("[1-9][0-9]{0,8}", revision):
            raise ReadError("Précise le numéro de PR dans revision.")
        pr = request("pulls/" + revision)
        sha = _sha(pr["head"]["sha"])
        baseline = _sha(pr["base"]["sha"])
        doc.url = origin + "/pull/" + revision
        doc.title = repo + " · PR " + revision
        doc.text = f'{pr["title"]}\n{pr["state"]}\n{pr.get("body") or ""}\n'
    else:
        if action != "tree" and _SHA.fullmatch(revision):
            sha = revision
        else:
            sha, tree = resolve(revision)
        doc.url = f"{origin}/tree/{sha}"
        doc.title = f"{repo} · {path or action} · {sha[:10]}"
    doc.extra["révision"] = sha
    if action == "tree":
        data = request("git/trees/" + tree, recursive="1")
        doc.text = "\n".join(f'{r["path"]}\t{r.get("size", "?")}' for r in data["tree"]
                             if r["type"] == "blob" and _under(r["path"], path))
        if data.get("truncated"):
            doc.gaps.append("GitHub a tronqué l’arborescence.")
    elif action == "file":
        if not path:
            raise ReadError("Précise le chemin du fichier.")
        encoded = quote(path, safe="/")
        data = fetch(f"https://raw.githubusercontent.com/{repo}/{sha}/{encoded}",
                     timeout=8, limit=MAX_CHARS * 2).data
        if b"\x00" in data or data.startswith(b"version https://git-lfs.github.com/spec/"):
            raise ReadError("Binaire ou pointeur LFS sans texte exploitable.")
        try:
            doc.text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ReadError("Fichier non textuel ou encodage inconnu.") from exc
        doc.url = f"{origin}/blob/{sha}/{encoded}"
        doc.extra["chemin"] = path
        doc.sections = [(m.start(), m[0].strip()) for m in re.finditer(
            r"(?m)^[ \t]*(?:(?:async )?(?:class|def|function) |#{1,6} ).{1,160}$", doc.text)]
    elif action == "history":
        history = request("commits", sha=sha, per_page=30, **({"path": path} if path else {}))
        doc.text = "\n".join(f'{r["sha"]} {r["commit"]["author"]["date"]} {r["commit"]["message"]}'
                             for r in history)
        if len(history) == 30:
            doc.gaps.append("Historique limité aux 30 derniers commits.")
    elif action in ("pull", "compare"):
        if action == "compare":
            baseline, _ = resolve(base or "main")
            doc.url = f"{origin}/compare/{baseline}...{sha}"
        doc.extra["base"] = baseline
        result = request("compare/" + baseline + "..." + sha, per_page=1)
        files = result.get("files", [])
        if len(files) >= 300 or (action == "pull" and len(files) != pr.get("changed_files")):
            doc.gaps.append("La comparaison reçue peut être incomplète.")
        doc.text += _patch(files, path, doc)
    else:
        raise ReadError("Lecture de dépôt inconnue.")
    if not doc.text:
        doc.gaps.append("Aucun fichier ou historique trouvé à cet emplacement.")
    doc.title = redact_text(doc.title)
    return doc.clean()
