"""Explicit provisioning. Runtime code only reads verified local files."""
from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import tempfile

MODEL_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
_MODEL = ("https://huggingface.co/sentence-transformers/"
          f"paraphrase-multilingual-MiniLM-L12-v2/resolve/{MODEL_REVISION}")
_BPE = "https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken"
BPE_FILE = "tokenizer/" + hashlib.sha1(_BPE.encode(), usedforsecurity=False).hexdigest()
FILES = {
    BPE_FILE: (_BPE, "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"),
    "tokenizer.json": (f"{_MODEL}/tokenizer.json",
                       "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8"),
    "encoder.onnx": (f"{_MODEL}/onnx/model_quint8_avx2.onnx",
                     "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f"),
}


def cache_dir() -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    if os.name == "nt" and Path("D:/Codex").is_dir():
        base = Path("D:/Codex/caches")
    return Path(os.environ.get("JADE_CONTEXT_CACHE") or base / "jade-context")


def verified(directory: Path, name: str) -> bool:
    try:
        with (directory / name).open("rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest() == FILES[name][1]
    except OSError:
        return False


def provision(directory: Path, name: str) -> None:
    if verified(directory, name):
        return
    import requests

    target = directory / name
    target.parent.mkdir(parents=True, exist_ok=True)
    url, expected = FILES[name]
    fd, filename = tempfile.mkstemp(dir=target.parent)
    try:
        digest = hashlib.sha256()
        with os.fdopen(fd, "wb") as output, requests.get(url, stream=True, timeout=(10, 90)) as response:
            response.raise_for_status()
            for chunk in response.iter_content(1024 * 1024):
                digest.update(chunk)
                output.write(chunk)
        if digest.hexdigest() != expected:
            raise ValueError(f"Empreinte invalide pour {name}")
        os.replace(filename, target)
    finally:
        Path(filename).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Ressources locales de contexte de Jade")
    parser.add_argument("--install", action="store_true", help="Télécharger les fichiers manquants")
    parser.add_argument("--count-only", action="store_true", help="Seulement le compteur")
    args = parser.parse_args()
    root = cache_dir()
    for name in ([BPE_FILE] if args.count_only else FILES):
        if args.install:
            provision(root, name)
        if not verified(root, name):
            raise SystemExit(f"Ressource absente ou invalide dans {root} — {name}")
        print(f"Vérifié — {name}")


if __name__ == "__main__":
    main()
