"""Compile the skinned long bob for the same mobile export on both clients."""

import argparse
import json
from pathlib import Path
import struct
import sys

from jade_r21_visual_qa import ROOT, BUNDLE, MANIFEST, WEB


def recipe(args):
    sys.path.insert(0, str(args.lab.resolve() / "tools/wardrobe"))
    from gesture.production import load
    from hair.production import compile_profile, deliver, describe

    if args.cache and args.cache.resolve().is_relative_to(ROOT):
        raise ValueError("Put the optional SDK cache outside the checkout")
    refs = load(BUNDLE / MANIFEST)["FileReferences"]
    moc = BUNDLE / refs["Moc"]
    recipe_path = ROOT / "jade-modeling/hair/long-bob.json"
    data, sample = compile_profile(
        recipe_path,
        moc,
        args.sdk_dir / "live2dcubismcore.min.js",
        cache=args.cache,
        browser=args.chromium,
    )
    pages = {mesh["n"]: mesh["tex"] for mesh in sample["geo"]}
    for panel in load(recipe_path)["panels"]:
        texture = BUNDLE / refs["Textures"][pages[panel["mesh"]]]
        with texture.open("rb") as atlas:
            header = atlas.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or list(struct.unpack(">II", header[16:24])) != panel["sheet"]:
            raise ValueError(f"Incorrect texture window for {panel['mesh']}")
    deliver(
        data,
        WEB / "r21-hair.json",
        {
            "strands.js": WEB / "strands.js",
            "StrandRig.java": ROOT / "android/jade/src/org/vtubephysicslab/hair/StrandRig.java",
        },
        args.check,
    )
    return describe(data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--lab", required=True, type=Path)
    cli.add_argument("--sdk-dir", required=True, type=Path)
    cli.add_argument("--chromium", type=Path)
    cli.add_argument("--cache", type=Path)
    cli.add_argument("--check", action="store_true", help="Compare without changing any delivered file.")
    print(json.dumps(recipe(cli.parse_args()), ensure_ascii=False))
