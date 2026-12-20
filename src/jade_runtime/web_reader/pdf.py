"""Separate untrusted PDF parsing from the voice process."""
import json
import os
from pathlib import Path
import subprocess
import sys

from ..avatar import child_environment
from .extract import Document
from .transport import ReadError


def extract_pdf(resource):
    script = Path(__file__).with_name("pdf_worker.py")
    env = child_environment(os.environ)
    flags = subprocess.CREATE_NO_WINDOW | subprocess.IDLE_PRIORITY_CLASS if os.name == "nt" else 0
    try:
        # Isolated mode ignores the working directory, PYTHONPATH and user site.
        result = subprocess.run([sys.executable, "-IB", str(script)], input=resource.data, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=16, check=True, creationflags=flags)
        data = json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise ReadError("PDF illisible ou trop complexe pour le lecteur local.") from exc
    if data.get("encrypted"):
        raise ReadError("Le PDF est protégé par un mot de passe.")
    doc = Document(resource.url, resource.url.rsplit("/", 1)[-1] or "PDF", "", kind="PDF")
    parts, missing = [], []
    offset = 0
    for i, text in enumerate(data["pages"], 1):
        title = f"Page {i}"
        doc.sections.append((offset, title))
        if not text:
            missing.append(i)
        part = f"{title}\n{text}\n"
        parts.append(part)
        offset += len(part)
    if missing:
        doc.gaps.append(f"{len(missing)} page(s) sans couche texte exploitable.")
    if data["limited"] or len(parts) != data["count"]:
        doc.gaps.append("Limite de lecture PDF atteinte.")
    doc.extra = {"pages_pdf": data["count"], "sans_texte": missing[:40]}
    doc.text = "".join(parts)
    if not parts:
        raise ReadError("Le PDF ne contient aucune page.")
    return doc.clean()
