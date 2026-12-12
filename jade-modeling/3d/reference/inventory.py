"""Rebuild the motion-channel inventory from the native r21 rig and its mobile manifest."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

MODELING = Path(__file__).resolve().parents[2]
PACKAGE = MODELING / "assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45"
WEB = MODELING.parent / "src/jade_runtime/mobile_web"
sys.path.insert(0, str(MODELING / "tools"))
from inspect_jade_moc3_runtime import inspect


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    data = path.read_bytes()
    if path.suffix == ".js":
        data = data.replace(b"\r\n", b"\n")
    return sha256(data).hexdigest()


def inventory(core):
    manifest = PACKAGE / "Jade_r21_mobile.model3.json"
    refs = read(manifest)["FileReferences"]
    hashes = {}
    for path in [manifest, PACKAGE / refs["Moc"], PACKAGE / refs["Physics"],
                 WEB / "avatar.js", WEB / "r21-face-details.js", WEB / "avatar-shake.js"]:
        hashes[path.relative_to(MODELING.parent).as_posix()] = digest(path)
    usages = defaultdict(lambda: defaultdict(list))
    for group, clips in refs["Motions"].items():
        for i, clip in enumerate(clips):
            path = PACKAGE / clip["File"]
            hashes[path.relative_to(MODELING.parent).as_posix()] = digest(path)
            for curve in read(path)["Curves"]:
                if curve["Target"] == "Parameter":
                    usages[curve["Id"]]["motions"].append(f"{group}/{i}")
    for expr in refs.get("Expressions", []):
        path = PACKAGE / expr["File"]
        hashes[path.relative_to(MODELING.parent).as_posix()] = digest(path)
        for param in read(path)["Parameters"]:
            usages[param["Id"]]["expressions"].append(expr["Name"])
    for group in read(PACKAGE / refs["Physics"])["PhysicsSettings"]:
        for direction, endpoint in [("Input", "Source"), ("Output", "Destination")]:
            for channel in group[direction]:
                usages[channel[endpoint]["Id"]]["physics" + direction].append(group["Id"])
    native = inspect(PACKAGE / refs["Moc"], core)
    channels = {}
    for p in native["parameters"]:
        channels[p["id"]] = {k: p[k] for k in ("min", "default", "max")}
        channels[p["id"]].update(usages.pop(p["id"], {}))
    return {
        "unit": "Native Cubism parameter units",
        "scope": "Native bounds, motion curves, expressions and physics routing. JavaScript composition is described in RECHERCHE.md.",
        "filesSha256": hashes,
        "drawableCount": len(native["drawables"]),
        "channels": channels,
        "fileChannelsAbsentFromMoc": dict(usages),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, required=True, help="Local licensed Cubism Core library")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("r21-channels.json"))
    args = parser.parse_args()
    result = inventory(args.core.resolve())
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(result['channels'])} native channels, {result['drawableCount']} drawables")
