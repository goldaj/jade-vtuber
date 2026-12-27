"""Verify the served Jade APK against this checkout without a phone or a network request."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import secrets
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from android.jade.garment_physics import check_garments
from src.jade_runtime.avatar_r21 import R21_MANIFEST, R21_MODEL, inventory, read_manifest
from src.jade_runtime.gestures import PILOTS
from src.jade_runtime.mobile_android import Companion
from src.jade_runtime.mobile_gateway import MobileGateway


class Receipt:
    """Consume the gateway's headers and stream the body without keeping the APK in RAM."""

    def __init__(self, digest=None):
        self.headers = b""
        self.small = bytearray()
        self.digest = digest
        self.length = 0

    def write(self, data):
        if not self.headers:
            if not data.endswith(b"\r\n\r\n"):
                raise ValueError("Invalid response headers")
            self.headers = data
            return
        self.length += len(data)
        if self.digest is not None:
            self.digest.update(data)
        elif self.length <= 65536:
            self.small.extend(data)
        else:
            raise ValueError("Unexpected response size")

    async def drain(self):
        pass


async def check_download(root: Path, package: Companion):
    # Exercise the actual metadata and download handlers with no account, listener or session.
    gateway = MobileGateway(None, None, token=secrets.token_urlsafe(32))
    gateway.companion_dir = root
    info = Receipt()
    await gateway._android_info(info)
    announced = json.loads(info.small)
    if (announced["version"], announced["digest"]) != (package.version, package.digest):
        raise ValueError("Update announcement does not match the APK")
    head = Receipt()
    await gateway._android_download(head, {}, head_only=True)
    tag = f'"{package.digest}"'
    if (not head.headers.startswith(b"HTTP/1.1 200 ") or head.length
            or f"Content-Length: {package.size}\r\n".encode() not in head.headers
            or f"ETag: {tag}\r\n".encode() not in head.headers):
        raise ValueError("HEAD response does not match the APK")
    sha = hashlib.sha256()
    split = package.size // 2
    for start, end in [(0, split - 1), (split, package.size - 1)]:
        row = Receipt(sha)
        await gateway._android_download(
            row, {"range": f"bytes={start}-{end}", "if-range": tag},
            f"/api/android/{package.digest}.apk",
        )
        expected = f"Content-Range: bytes {start}-{end}/{package.size}\r\n".encode()
        if (not row.headers.startswith(b"HTTP/1.1 206 ") or expected not in row.headers
                or row.length != end - start + 1):
            raise ValueError("Unexpected range response")
    if sha.hexdigest() != package.digest:
        raise ValueError("Resumed download differs from the signed APK")


def check_artwork(archive: zipfile.ZipFile):
    prefix = "assets/models/next/"
    files, model = inventory(*read_manifest(R21_MODEL, R21_MANIFEST),
                             web_root=ROOT / "src/jade_runtime/mobile_web")
    names = archive.namelist()
    expected = {prefix + name for name in (*files, "Jade.model3.json")}
    if sorted(name for name in names if name.startswith(prefix)) != sorted(expected):
        raise ValueError("Unexpected r21 files in the APK")
    reserved = {"jade_local", "jade_local.png", "outfit-local.json", "config-local.png", "chambre-locale.png"}
    if any(reserved.intersection(name.casefold().split("/")) for name in names):
        raise ValueError("Private outfit material in the APK")
    if json.loads(archive.read(prefix + "Jade.model3.json")) != model:
        raise ValueError("Unexpected r21 manifest in the APK")
    for name, (path, _) in files.items():
        if name == "Jade.model3.json":
            continue
        with archive.open(prefix + name) as embedded, path.open("rb") as source:
            if hashlib.file_digest(embedded, "sha256").digest() != hashlib.file_digest(source, "sha256").digest():
                raise ValueError(f"Different r21 asset in the APK: {name}")
    return len(files)


def check_gestures(archive: zipfile.ZipFile):
    """Match the two client assets and the semantic choices to this exact rig."""
    art = ROOT / "src/jade_runtime/mobile_web"
    for name in ("r21-hands.png", "r21-joints.json"):
        key = "assets/" + name
        if archive.namelist().count(key) != 1 or archive.read(key) != (art / name).read_bytes():
            raise ValueError(f"Missing, duplicate or stale gesture asset: {name}")
    table = json.loads(archive.read("assets/r21-joints.json"))
    if set(table["clips"]) != set(PILOTS):
        raise ValueError("Gesture catalogue does not match the mobile contract")
    prefix = "assets/models/next/"
    model = json.loads(archive.read(prefix + "Jade.model3.json"))
    with archive.open(prefix + model["FileReferences"]["Moc"]) as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != table["export"]:
            raise ValueError("Gesture table does not match the exported MOC")
    return len(table["clips"])


def check_hair(archive: zipfile.ZipFile):
    """Keep the bob, fringe and clip bound to the exact export on both clients."""
    name = "r21-hair.json"
    key = "assets/" + name
    source = ROOT / "src/jade_runtime/mobile_web" / name
    if archive.namelist().count(key) != 1 or archive.read(key) != source.read_bytes():
        raise ValueError("Missing, duplicate or stale hair asset")
    table = json.loads(archive.read(key))
    prefix = "assets/models/next/"
    model = json.loads(archive.read(prefix + "Jade.model3.json"))
    with archive.open(prefix + model["FileReferences"]["Moc"]) as moc:
        if hashlib.file_digest(moc, "sha256").hexdigest() != table["export"]:
            raise ValueError("Hair table does not match the exported MOC")
    panels = {p["name"]: p for p in table["panels"]}
    required = {"BOB_BACK", "BOB_LOCK_L", "BOB_LOCK_R", "BOB_BOW", "RESTORED_HAIR_CAP"}
    if (table["format"] != "hair-v1" or table["prefix"] != "JAD_R21_"
            or panels.keys() != required or len(table["panels"]) != len(required)):
        raise ValueError("Missing or duplicate hair panel")
    locks = 0
    for side in ("BOB_LOCK_L", "BOB_LOCK_R"):
        panel = panels[side]
        count = sum(p["kind"] == "free" for p in panel["probes"])
        if not count or not panel["turn"] or not panel["grid"]:
            raise ValueError("Incomplete lock or head binding")
        locks += count
    back = panels["BOB_BACK"]
    guides = {p["id"] for p in back["probes"] if p["kind"] == "guide"}
    ends = {p["id"] for p in back["probes"] if p["kind"] == "free"}
    source = back["count"]
    volume = back["weights"][:6 * source]
    if (len(guides) < 7 or len(ends) < 2 or len(back["uv"]) <= 2 * source
            or len(volume) != 6 * source
            or not any(any(volume[i::6]) for i in (1, 2, 4, 5))):
        raise ValueError("Incomplete rear hair motion")
    return locks + len(ends)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path, help="Private profile containing the android directory")
    args = parser.parse_args()
    package = Companion.current(args.profile)
    if package is None:
        raise SystemExit("No complete Jade update available.")
    descriptor = json.loads((args.profile / "android/jade-android.json").read_text(encoding="utf-8"))
    manifest = ET.parse(Path(__file__).with_name("AndroidManifest.xml")).getroot()
    ns = "{http://schemas.android.com/apk/res/android}"
    if (manifest.get("package") != "fr.goldaj.jade.recette"
            or package.version != manifest.get(ns + "versionName")
            or descriptor["code"] != int(manifest.get(ns + "versionCode"))):
        raise SystemExit("Version of the offer does not match the Android release.")
    asyncio.run(check_download(args.profile, package))
    with zipfile.ZipFile(package.path) as apk:
        count = check_artwork(apk)
        garment_count = check_garments(apk)
        gesture_count = check_gestures(apk)
        lock_count = check_hair(apk)
    print(json.dumps({"version": package.version, "code": descriptor["code"], "bytes": package.size,
                      "offer": True, "verified_ranges": 2, "verified_r21_files": count,
                      "verified_garment_files": garment_count, "verified_gestures": gesture_count,
                      "verified_hair_locks": lock_count}))


if __name__ == "__main__":
    main()
