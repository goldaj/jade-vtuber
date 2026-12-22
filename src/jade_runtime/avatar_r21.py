"""Single Cubism inventory for the r21 window and the mobile gateway.

This module also runs beside avatar_renderer.py without importing the bot.
"""
import json
from pathlib import Path, PurePosixPath
import re

ROOT = Path(__file__).resolve().parents[2]
R21_MODEL = (ROOT / "jade-modeling/assets/live2d/r21_professional_art/livraison"
             / "Jade_r21_v45_1/Jade_r21_v45")
R21_PUBLIC_PREFIX = "public-v1/"
MODEL_FILE = re.compile(r"[A-Za-z0-9_./-]{1,140}\Z")
R21_MANIFEST = "Jade_r21_mobile.model3.json"
R21_OUTFITS = ("green", "base", "gothic", "winter", "rose")
R21_EXPRESSIONS = ("Blink", "WinkL", "WinkR", "Surprised")
INTENT_GROUPS = {label: label.capitalize() for label in (
    "neutral", "playful", "excited", "curious", "tender", "reassuring",
    "serious", "sad", "angry", "surprised",
)}


def local_asset(name: str, directory: Path) -> Path:
    if (not isinstance(name, str) or not MODEL_FILE.fullmatch(name)
            or name.startswith(R21_PUBLIC_PREFIX)
            or any(part in ("", ".", "..") for part in name.split("/"))):
        raise ValueError("invalid model asset reference")
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("model bundle unavailable")
    path = directory
    for part in PurePosixPath(name).parts:
        path = path / part
        if path.is_symlink():
            raise ValueError("symlink in model bundle")
    if (not path.resolve(strict=True).is_relative_to(directory.resolve())
            or not path.is_file() or not 0 < path.stat().st_size <= 40_000_000):
        raise ValueError("invalid model asset")
    with path.open("rb") as asset:
        prefix = asset.read(128)
    if prefix.startswith(b"version https://git-lfs.github.com/spec/v1"):
        raise ValueError("model asset not materialized")
    if ((path.suffix.lower() == ".moc3" and not prefix.startswith(b"MOC3"))
            or (path.suffix.lower() == ".png" and not prefix.startswith(b"\x89PNG\r\n\x1a\n"))):
        raise ValueError("invalid model binary asset")
    return path


def dependency(name, directory):
    path = local_asset(name, directory)
    if path.suffix.lower() == ".json" and (path.stat().st_size > 8_000_000 or
            not isinstance(json.loads(path.read_text(encoding="utf-8")), dict)):
        raise ValueError("invalid model JSON asset")
    return path


def read_manifest(base: Path, name: str) -> tuple[Path, str]:
    manifest = local_asset(name, base)
    if manifest.stat().st_size > 1_000_000:
        raise ValueError("oversized model manifest")
    return manifest, manifest.read_text(encoding="utf-8")


def inventory(manifest: Path, raw: str, *, web_root: Path | None = None) -> tuple[dict, dict]:
    """Inventory only declared resources. The four PWA overlays stay optional on PC."""
    base = manifest.parent
    model = json.loads(raw)
    if not isinstance(model, dict) or model.get("Version") != 3:
        raise ValueError("invalid model manifest")
    refs = model.get("FileReferences")
    if not isinstance(refs, dict):
        raise ValueError("invalid model references")
    allowed = {"Jade.model3.json": (manifest, base)}

    def include(name, suffixes, directory=base):
        if not isinstance(name, str) or PurePosixPath(name).suffix.lower() not in suffixes:
            raise ValueError("invalid model asset type")
        allowed[name] = (dependency(name, directory), directory)
        if len(allowed) > 256:
            raise ValueError("too many model assets")

    include(refs.get("Moc"), {".moc3"})
    textures = refs.get("Textures")
    if not isinstance(textures, list) or not 1 <= len(textures) <= 64:
        raise ValueError("model requires 1-64 textures")
    for name in textures:
        include(name, {".png"})
    for key in ("DisplayInfo", "Physics", "Pose", "UserData"):
        if key in refs:
            include(refs[key], {".json"})
    expressions = refs.get("Expressions", [])
    motions = refs.get("Motions", {})
    if not isinstance(expressions, list) or not isinstance(motions, dict):
        raise ValueError("invalid model animations")
    groups = [expressions, *motions.values()]
    for group in groups:
        if not isinstance(group, list):
            raise ValueError("invalid model animation group")
        for entry in group:
            if not isinstance(entry, dict):
                raise ValueError("invalid model animation")
            include(entry.get("File"), {".json"})
            if "Sound" in entry:
                include(entry["Sound"], {".wav", ".mp3", ".ogg"})
    if web_root is not None:
        for name in R21_EXPRESSIONS:
            filename = f"r21-expressions/{name}.exp3.json"
            include(filename, {".json"}, web_root)
            expressions.append({"Name": name, "File": filename})
        refs["Expressions"] = expressions

    return allowed, model


def native_manifest(base: Path, *, web_root: Path | None = None) -> Path:
    manifest, raw = read_manifest(base, R21_MANIFEST)
    _, model = inventory(manifest, raw, web_root=web_root)
    refs = model["FileReferences"]
    groups = refs.get("Motions", {})
    if not groups.get("Idle") or any(len(groups.get(name, [])) != 2 for name in INTENT_GROUPS.values()):
        raise ValueError("r21 requires Idle and two motions per intent")
    if not any(isinstance(group, dict) and group.get("Name") == "LipSync"
               and "ParamMouthOpenY" in group.get("Ids", []) for group in model.get("Groups", [])):
        raise ValueError("missing r21 lip sync")
    return manifest
