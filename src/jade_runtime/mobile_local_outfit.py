"""One owner-enrolled material for the built-in mobile rig, outside all public assets."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import socket
import struct
import tempfile
import threading

from .avatar_r21 import ROOT, R21_MANIFEST, R21_MODEL, inventory, local_asset, read_manifest
from .perception import validated_png

ROUTE = "/api/avatar/outfit-local"
CONFIG = "outfit-local.json"
PAGE = 4
EDGE = 2048
LIMIT = 17_000_000


def _sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _host(directory):
    # The registration belongs to this private PC profile, never to the APK.
    tag = socket.gethostname().casefold() + "\n" + str(directory.resolve(strict=True))
    return hashlib.sha256(tag.encode("utf-8")).hexdigest()


def _stamp(path):
    info = path.stat()
    if not path.is_file() or path.is_symlink() or not info.st_size:
        raise ValueError("unavailable asset")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _page(path):
    if path.stat().st_size > LIMIT:
        raise ValueError("oversized page")
    data = path.read_bytes()
    if data[16:26] != struct.pack(">IIBB", EDGE, EDGE, 8, 6):
        raise ValueError("expected RGBA8 outfit atlas")
    if validated_png(data, max_bytes=LIMIT, max_pixels=EDGE * EDGE) != data:
        raise ValueError("expected a metadata-free atlas")
    return data


@dataclass(frozen=True)
class _Package:
    page: Path
    files: tuple[Path, ...]
    source: str
    moc: str
    digest: str
    size: int

    def offer(self):
        return {"sha256": self.digest, "moc": self.moc, "bytes": self.size}


def _inspect(root: Path, public: Path) -> _Package:
    if (not root.is_absolute() or root.is_symlink() or root.resolve(strict=True).is_relative_to(ROOT)
            or root.resolve().is_relative_to(public.resolve())):
        raise ValueError("use a private directory outside the project")
    source = local_asset("jade_local.png", root)
    manifest, raw = read_manifest(root / "Jade_local", R21_MANIFEST)
    original, expected = read_manifest(public, R21_MANIFEST)
    if raw != expected:
        raise ValueError("incompatible model")
    files, model = inventory(manifest, raw)
    refs = model["FileReferences"]
    page_name = refs["Textures"][PAGE]
    page = files[page_name][0]
    paths = [source, manifest, original, page]
    for name, (path, _) in files.items():
        if path == manifest or name == page_name:
            continue
        counterpart = local_asset(name, public)
        if _sha(path) != _sha(counterpart):
            raise ValueError("incompatible rig or model asset")
        paths.extend((path, counterpart))
    data = _page(page)
    digest = hashlib.sha256(data).hexdigest()
    artwork = _sha(source)
    base = local_asset(page_name, public)
    if digest in (artwork, _sha(base)):
        raise ValueError("expected an alternate compiled atlas")
    return _Package(page, tuple([*paths, base]), artwork, _sha(files[refs["Moc"]][0]), digest, len(data))


def enroll(directory: Path, root: Path, *, public=R21_MODEL, replace=False):
    """Validate first. An incomplete replacement leaves the current selection intact."""
    if directory.resolve().is_relative_to(ROOT):
        raise ValueError("profile must be private")
    package = _inspect(root, public)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / CONFIG
    config = {"version": 1, "profile": _host(directory), "root": str(root.resolve()),
              "source": package.source, **package.offer()}
    if target.exists() and not replace:
        raise FileExistsError("already registered, use --replace")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as stream:
        json.dump(config, stream, indent=2)
        stream.write("\n")
    temporary = Path(stream.name)
    try:
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return package.offer()


class LocalOutfit:
    """Check all registered files on every heartbeat. Cache stamps, never image bytes."""
    def __init__(self, directory, *, public=R21_MODEL):
        self.config = Path(directory) / CONFIG
        self.public = Path(public)
        self._lock = threading.Lock()
        self._cache = None

    def _checked(self):
        version = _stamp(self.config)
        if version[2] > 8192:
            raise ValueError("invalid registration")
        host = _host(self.config.parent)
        if self._cache:
            key, package, stamps = self._cache
            if key == (host, version) and tuple(map(_stamp, package.files)) == stamps:
                return package
        config = json.loads(self.config.read_text(encoding="utf-8"))
        if not isinstance(config, dict) or config.get("version") != 1 or config.get("profile") != host:
            raise ValueError("unregistered profile")
        package = _inspect(Path(config["root"]), self.public)
        if (config.get("source") != package.source
                or any(config.get(k) != v for k, v in package.offer().items())
                or _stamp(self.config) != version):
            raise ValueError("material changed")
        self._cache = (host, version), package, tuple(map(_stamp, package.files))
        return package

    def current(self, *, download=False):
        with self._lock:
            try:
                package = self._checked()
                if not download:
                    return package.offer()
                data = _page(package.page)
                if hashlib.sha256(data).hexdigest() == package.digest:
                    return data
            except (OSError, ValueError, TypeError, KeyError, IndexError, RuntimeError):
                pass
            self._cache = None
            return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-dir", required=True, type=Path)
    parser.add_argument("--register", type=Path, help="Local folder holding the source and compatible model")
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    if args.register:
        enroll(args.private_dir, args.register.resolve(strict=True), replace=args.replace)
    ready = bool(LocalOutfit(args.private_dir).current(download=True))
    print(json.dumps({"available": ready}))
    return 0 if ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
