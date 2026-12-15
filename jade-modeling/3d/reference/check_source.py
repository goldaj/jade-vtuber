"""Verify the mobile manifest, source files and baked clips in a normal or pointer-only checkout."""

import hashlib
import json
from pathlib import Path
import struct


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INVENTORY = HERE / "r21-channels.json"
GLB = HERE.parent / "model/jade.glb"
POINTER = b"version https://git-lfs.github.com/spec/v1\n"


def file_hash(path):
    data = path.read_bytes()
    if data.startswith(POINTER):
        return next(line.split(b"sha256:", 1)[1].decode() for line in data.splitlines() if line.startswith(b"oid sha256:"))
    if path.suffix == ".js":
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def main():
    inventory = json.loads(INVENTORY.read_bytes())
    paths = inventory["filesSha256"]
    for relative, expected in paths.items():
        if file_hash(ROOT / relative) != expected:
            raise ValueError(f"Mobile reference changed: {relative}. Rebuild the inventory and review the calibration.")
    manifest_path = ROOT / next(p for p in paths if p.endswith("/Jade_r21_mobile.model3.json"))
    manifest = json.loads(manifest_path.read_bytes())
    expected_clips = {}
    for group, motions in manifest["FileReferences"]["Motions"].items():
        for i, motion in enumerate(motions):
            name = group if group == "Idle" else group + "_" + "AB"[i]
            source = manifest_path.parent / motion["File"]
            motion = json.loads(source.read_bytes())
            duration = motion["Meta"]["Duration"]
            parameters = {curve["Id"] for curve in motion["Curves"] if curve["Target"] == "Parameter"}
            expected_clips[name] = (file_hash(source), duration, parameters)

    with GLB.open("rb") as stream:
        magic, version, _, size, kind = struct.unpack("<4sIII4s", stream.read(20))
        if (magic, version, kind) != (b"glTF", 2, b"JSON"):
            raise ValueError("Fetch the released GLB with Git LFS.")
        clips = json.loads(stream.read(size))["animations"]
    actual = {}
    for clip in clips:
        extra = clip["extras"]
        if extra["unmapped"]:
            raise ValueError(f"{clip['name']} has unmapped r21 parameters: {', '.join(extra['unmapped'])}")
        held = set(extra.get("heldAtRest", []))
        expected_held = set()
        if clip["name"] == "Idle":
            expected_held = {"ParamJadeWeightShift", "ParamJadeLegRelaxL", "ParamJadeLegRelaxR"}
        if held != expected_held or held.intersection(extra["mapped"]):
            raise ValueError(f"{clip['name']} has unexpected support controls at rest")
        actual[clip["name"]] = (extra["sha256"], extra["duration"], set(extra["mapped"]) | held)
    if len(clips) != len(expected_clips) or actual != expected_clips:
        raise ValueError("The animations in jade.glb differ from the r21 manifest.")
    channels = set.union(*(row[2] for row in expected_clips.values()))
    print(f"{len(paths)} source hashes, {len(clips)} glTF clips and {len(channels)} source parameters agree with r21.")


if __name__ == "__main__":
    main()
