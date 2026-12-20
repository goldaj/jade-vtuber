"""Install the optional, on-demand Jade search engine in an existing Ubuntu WSL.

Run once from the Windows checkout. No Linux system packages, daemon or port.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.jade_runtime.web_providers.searxng import REVISION, WSL_ROOT  # noqa: E402

TOOLS = Path("D:/Codex/tools/jade-searxng")
TEMP = Path("D:/Codex/tmp")
SOURCE_HASH = "8e1b36da47855d114cb44ab8682a9157ebef147ab8816a03474050ed8f40bb69"
WHEEL_HASH = "db600d1278ae358b79cad74f956e1e147a9d234303dbf67c2749bb9f0446bb66"
PYTHON = f"{WSL_ROOT}/interpreters/cpython-3.12-linux-x86_64-gnu/bin/python3"


def linux(*args):
    subprocess.run([
        "wsl.exe", "-d", "Ubuntu", "--cd", "/", "--exec", "nice", "-n", "16",
        "env", "-i", "PATH=/usr/bin:/bin", "LANG=C.UTF-8", f"HOME={WSL_ROOT}/user",
        f"TMPDIR={WSL_ROOT}/user", "UV_CACHE_DIR=/mnt/d/Codex/caches/jade-uv",
        f"UV_PYTHON_INSTALL_DIR={WSL_ROOT}/interpreters", "UV_LINK_MODE=copy",
        "UV_CONCURRENT_INSTALLS=1", "UV_CONCURRENT_DOWNLOADS=2", *args],
        check=True, stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)


def prepare(work):
    folder = f"searxng-{REVISION}"
    if not (TOOLS / folder).exists():
        archive = work / "searxng.zip"
        with requests.get(f"https://codeload.github.com/searxng/searxng/zip/{REVISION}",
                          timeout=60, stream=True) as response:
            response.raise_for_status()
            with archive.open("wb") as target:
                shutil.copyfileobj(response.raw, target)
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != SOURCE_HASH:
                raise RuntimeError("Archive SearXNG différente de la version vérifiée")
        with zipfile.ZipFile(archive) as source:
            for entry in source.namelist():
                if not (work / entry).resolve().is_relative_to((work / folder).resolve()):
                    raise RuntimeError("Chemin d’archive invalide")
            source.extractall(work)
        (work / folder).rename(TOOLS / folder)
    if not (TOOLS / "uv").exists():
        requirements = work / "bootstrap.txt"
        requirements.write_text("uv==0.14.0 --hash=sha256:" + WHEEL_HASH + "\n", encoding="ascii")
        subprocess.run([sys.executable, "-m", "pip", "download", "--no-cache-dir",
                        "--no-deps", "--only-binary=:all:", "--platform", "manylinux_2_17_x86_64",
                        "--require-hashes", "-r", str(requirements), "-d", str(work)], check=True)
        with zipfile.ZipFile(next(work.glob("uv-*.whl"))) as wheel:
            name = next(n for n in wheel.namelist() if n.endswith("/scripts/uv"))
            with wheel.open(name) as binary, (work / "uv").open("xb") as target:
                shutil.copyfileobj(binary, target)
        (work / "uv").rename(TOOLS / "uv")
    if not (TOOLS / "settings.yml").exists():
        shutil.copyfile(ROOT / "config/web/searxng.yml", TOOLS / "settings.yml")


def main():
    if sys.platform != "win32" or not shutil.which("wsl.exe") or not Path("D:/").exists():
        raise SystemExit("Utiliser Windows, D: et une distribution WSL Ubuntu existante.")
    TEMP.mkdir(parents=True, exist_ok=True)
    (TOOLS / "user").mkdir(parents=True, exist_ok=True)
    linux("test", "-d", WSL_ROOT)
    with tempfile.TemporaryDirectory(dir=TEMP) as work:
        prepare(Path(work))
    uv = WSL_ROOT + "/uv"
    linux("chmod", "u+x", uv)
    linux(uv, "python", "install", "3.12", "--no-bin")
    linux(uv, "pip", "install", "--no-build", "--python", PYTHON,
          "--target", WSL_ROOT + "/lib", "-r", f"{WSL_ROOT}/searxng-{REVISION}/requirements.txt")
    print("SearXNG prêt sur ce PC. Aucun fournisseur actif n’a été modifié.")


if __name__ == "__main__":
    main()
