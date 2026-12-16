"""Measure fine painted detail on a two-pixel dolly using captured frames.

Use paired art-filtre-hd / art-filtre runs. A double-size control reduced
by a 2x2 area mean is a sampling comparison, never a quality score. Report
also the first difference of the residual: a sharp still can shimmer as
the camera moves. Keep eyelids and silhouettes in the portrait windows.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


REGIONS = {
    "front": (186, 168, 535, 415),
    "turn": (99, 164, 479, 410),
    "dress": (263, 264, 457, 561),
    "side": (261, 229, 431, 570),
}


def sample(folder, name, i, scale):
    x, y, x1, y1 = [v * scale for v in REGIONS[name]]
    with Image.open(folder / f"{name}-{i}.png") as f:
        if f.size != (720 * scale, 960 * scale):
            raise ValueError(f"{folder}: expected {scale}x capture")
        rgb = np.asarray(f, dtype=np.float32)[y:y1, x:x1, :3]
    if scale == 2:
        rgb = (rgb[::2, ::2]+rgb[1::2, ::2]+rgb[::2, 1::2]+rgb[1::2, 1::2]) * .25
    return rgb


def manifest(folder):
    data = json.loads((folder/"captures.json").read_text(encoding="utf-8"))
    return [data[k] for k in ("glbSha256", "chromium", "angle", "cameras", "defaultClip", "defaultTimeMs")]


def compare(ref, folder, name):
    total = delta = peak = 0.
    previous = None
    for i, frame in enumerate(ref):
        diff = sample(folder, name, i, 1) - frame
        total += abs(diff).mean()
        if previous is not None:
            derivative = abs(diff-previous)
            delta += derivative.mean()
            peak += np.percentile(derivative, 99)
        previous = diff
    return [round(float(x), 3) for x in (total/len(ref), delta/(len(ref)-1), peak/(len(ref)-1))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("captures", nargs="+", type=Path)
    args = parser.parse_args()
    control = manifest(args.reference)
    for folder in args.captures:
        if manifest(folder) != control:
            raise ValueError(f"{folder}: different asset, lens, browser or camera path")
    print("Capture / mean absolute error, temporal residual mean and p99 (8-bit RGB)")
    for name in REGIONS:
        frames = [sample(args.reference, name, i, 2) for i in range(17)]
        print(name, json.dumps({folder.name: compare(frames, folder, name) for folder in args.captures}))


if __name__ == "__main__":
    main()
