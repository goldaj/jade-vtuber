"""Split the shared model's physics for the Android frame clock, without a second rig."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREFIX = "assets/garments/"
WINTER = {"ParamJadeKnitHem", "ParamJadeTieL", "ParamJadeTieR"}


def subset(source, groups, *, cloth=False, extra_labels=()):
    meta = source["Meta"]
    labels = {row["Id"]: row for row in meta["PhysicsDictionary"]}
    labels.update((row["Id"], row) for row in extra_labels)
    selected = dict(meta, PhysicsDictionary=[labels[g["Id"]] for g in groups],
                    PhysicsSettingCount=len(groups), TotalInputCount=sum(len(g["Input"]) for g in groups),
                    TotalOutputCount=sum(len(g["Output"]) for g in groups),
                    VertexCount=sum(len(g["Vertices"]) for g in groups))
    if cloth:
        selected["Fps"] = 60
    return json.dumps(dict(source, Meta=selected, PhysicsSettings=groups),
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def outputs(groups):
    return [out["Destination"]["Id"] for g in groups for out in g["Output"]]


def payload():
    from src.jade_runtime.avatar_r21 import R21_MODEL, R21_MANIFEST

    refs = json.loads((R21_MODEL / R21_MANIFEST).read_bytes())["FileReferences"]
    active = json.loads((R21_MODEL / refs["Physics"]).read_bytes())
    groups = active["PhysicsSettings"]
    body = [g for g in groups if not g["Id"].startswith(("PhysicsHiver", "PhysicsCloth"))]
    fabrics = [g for g in groups if g["Id"].startswith("PhysicsCloth")]
    winter = [g for g in groups if g["Id"].startswith("PhysicsHiver")]
    destinations = outputs(groups)
    if not fabrics or set(outputs(winter)) != WINTER or len(destinations) != len(set(destinations)):
        raise ValueError("Invalid garment channels")
    # Keep the original frame clock and the hair chain order. The shake's
    # extra velocity must never feed the ears or the arms.
    loose = [g for g in body if g["Id"].startswith(("PhysicsR21Hair", "PhysicsR21Skirt"))]
    pose = [g for g in body if g not in loose]
    yield PREFIX + "body.physics3.json", subset(active, pose)
    yield PREFIX + "hair-skirt.physics3.json", subset(active, loose)
    yield PREFIX + "B.physics3.json", subset(active, winter + fabrics, cloth=True)

    # Older installs can have one of two explicit preferences. Only the original
    # three winter outputs differ. Never include the study's MOC or its textures.
    for mode in ("A1", "A2"):
        source = ROOT / f"jade-modeling/recherche/hiver-v57/runtime/{mode}.physics3.json"
        previous = json.loads(source.read_bytes())
        saved = previous["PhysicsSettings"][len(body):]
        if (previous["PhysicsSettings"][:len(body)] != body
                or sorted(outputs(saved)) != sorted(WINTER)):
            raise ValueError("Incompatible Cozy preset")
        yield PREFIX + mode + ".physics3.json", subset(
            active, saved + fabrics, cloth=True, extra_labels=previous["Meta"]["PhysicsDictionary"])


def check_garments(archive):
    expected = dict(payload())
    names = [x for x in archive.namelist() if x.startswith((PREFIX, "assets/models/dynamic/"))]
    if sorted(names) != sorted(expected):
        raise ValueError("Unexpected garment files in the APK")
    for path, data in expected.items():
        if archive.read(path) != data:
            raise ValueError(f"Different garment physics in the APK: {path}")
    return len(expected)
