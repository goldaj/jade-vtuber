"""Package the isolated v57 study without changing or copying the base model inventory."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "jade-modeling/recherche/hiver-v57"
PREFIX = "assets/models/dynamic/"
CHANNELS = {"ParamJadeKnitHem", "ParamJadeTieL", "ParamJadeTieR"}


def textile_physics(original, study, group_count):
    """The base solver already animates the character. Substep only the new groups."""
    count = len(original["PhysicsSettings"])
    meta = study["Meta"]
    groups = study["PhysicsSettings"][count:]
    if (study["PhysicsSettings"][:count] != original["PhysicsSettings"]
            or meta["PhysicsDictionary"][:count] != original["Meta"]["PhysicsDictionary"]
            or len(groups) != group_count):
        raise ValueError("Unexpected physics base for Test dynamique")
    outputs = [out["Destination"]["Id"] for g in groups for out in g["Output"]]
    if set(outputs) != CHANNELS or len(outputs) != len(CHANNELS):
        raise ValueError("Unexpected textile channels for Test dynamique")
    isolated = dict(meta, PhysicsDictionary=meta["PhysicsDictionary"][count:],
                    Fps=60, PhysicsSettingCount=len(groups),
                    TotalInputCount=sum(len(g["Input"]) for g in groups),
                    TotalOutputCount=len(outputs), VertexCount=sum(len(g["Vertices"]) for g in groups))
    return json.dumps(dict(study, Meta=isolated, PhysicsSettings=groups),
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def payload():
    """Only these five assets belong to the APK. Reject stale studies and LFS pointers."""
    from src.jade_runtime.avatar_r21 import R21_MODEL, R21_MANIFEST

    checks = json.loads((STUDY / "empreintes.json").read_bytes())

    def read(path, digest):
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != digest:
            raise ValueError(f"Incompatible asset for Test dynamique: {path.name}")
        return content

    def study(name):
        return read(STUDY / name, checks[name])

    hashes = json.loads(study("profil.json"))["hashes"]
    refs = json.loads(read(R21_MODEL / R21_MANIFEST, hashes["manifest"]))["FileReferences"]
    read(R21_MODEL / refs["Moc"], hashes["moc"])
    original = json.loads(read(R21_MODEL / refs["Physics"], hashes["physics"]))
    for name in ("Jade_Hiver_Etude.moc3", "texture_04.png"):
        yield PREFIX + name, study("runtime/" + name)
    for count, mode in enumerate(("A1", "A2", "B"), 1):
        name = f"{mode}.physics3.json"
        yield PREFIX + name, textile_physics(original, json.loads(study("runtime/" + name)), count)


def check_dynamic(archive):
    expected = dict(payload())
    if sorted(x for x in archive.namelist() if x.startswith(PREFIX)) != sorted(expected):
        raise ValueError("Unexpected Test dynamique files in the APK")
    for path, data in expected.items():
        if archive.read(path) != data:
            raise ValueError(f"Different Test dynamique asset in the APK: {path}")
    return len(expected)
