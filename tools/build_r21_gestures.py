"""Calibrate and package r21 motion from existing art. All caches stay outside Git."""

import argparse
import json
from pathlib import Path
import struct
import sys
from jade_r21_visual_qa import ROOT, BUNDLE, MANIFEST, WEB

SOURCE = ROOT / "jade-modeling" / "gestures"
JAVA = ROOT / "android/jade/src/org/vtubephysicslab/gesture"
DRAWING = ROOT / "jade-modeling/assets/live2d/r21_professional_art/working_v005/Jade_r21_v60_rose.cmo3"


def recipe(args):
    sys.path.insert(0, str(args.lab.resolve() / "tools/wardrobe"))
    from gesture.production import bind, load, deliver, produce
    from gesture.check import diagnose
    from gesture.builder import compile_motion

    profile = load(SOURCE / "r21.json")
    clips = [load(f) for f in sorted(SOURCE.glob("[0-9][0-9]-*.json"))]
    moc = BUNDLE / load(BUNDLE / MANIFEST)["FileReferences"]["Moc"]
    with (WEB / "r21-hands.png").open("rb") as atlas:
        header = atlas.read(26)
    if (
        header[:8] != b"\x89PNG\r\n\x1a\n"
        or header[25] != 6
        or list(struct.unpack(">II", header[16:24])) != profile["atlas"]
    ):
        raise ValueError("Invalid RGBA hand sheet")
    if args.cache and args.cache.resolve().is_relative_to(ROOT):
        raise ValueError("Put private cache outside checkout")
    sample, tree = bind(
        profile,
        args.source,
        moc,
        args.sdk_dir / "live2dcubismcore.min.js",
        cache=args.cache,
        browser=args.chromium,
    )
    data, metrics = produce(profile, clips, sample, tree)
    diagnose(profile, {c["id"]: compile_motion(profile, c, sample, reflected=True) for c in clips})
    deliver(
        data,
        WEB / "r21-joints.json",
        {
            "articulation.js": WEB / "articulation.js",
            "java/MotionPlayer.java": JAVA / "MotionPlayer.java",
            "java/MotionRig.java": JAVA / "MotionRig.java",
        },
        args.check,
    )
    return metrics


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lab", required=True, type=Path)
    cli.add_argument("--sdk-dir", required=True, type=Path)
    cli.add_argument("--chromium", type=Path)
    cli.add_argument("--source", type=Path, default=DRAWING)
    cli.add_argument("--cache", type=Path)
    cli.add_argument("--check", action="store_true", help="Compare without changing any delivered file.")
    print(json.dumps(recipe(cli.parse_args()), ensure_ascii=False))
