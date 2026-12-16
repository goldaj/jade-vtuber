"""Report frontal proportions against Jade's 2D portrait, never an artistic score.

The fixed 'art' camera covers the width of the drawing. Coordinates are expressed
on a 480 px wide portrait with no registration to the eyes and no pose fitting.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


DRAWING = Path(__file__).resolve().parents[2] / "reports" / "Jade_portrait_frontal_mobile_develop_990dfbe.png"
SCALE = 480
BANDS = {"crown": (80, 155), "ears": (163, 221), "temple": (222, 270), "hair": (275, 420)}


def sample_portrait(path):
    with Image.open(path) as image:
        pixels = np.asarray(image.convert("RGB"), dtype=np.int16)
    h, w, _ = pixels.shape
    scale = SCALE / w
    y, x = np.indices((h, w), dtype=np.float32)
    y = (y + .5) * scale
    x = (x + .5) * scale
    background = np.median(pixels[:10, :10], axis=(0, 1))
    character = np.max(abs(pixels - background), axis=-1) > 16
    red, green, blue = pixels.transpose(2, 0, 1)
    centres = []
    areas = []
    for side in (-1, 1):
        horizontal = side * (x - 240)
        iris = (horizontal > 10) & (horizontal < 71) & (y > 199) & (y < 248)
        iris &= (blue - red > 49) & (blue - green > 12) & (blue > 89)
        if iris.sum() < 50:
            raise ValueError(f"No iris detected on {side} in {path}")
        centres.append(np.array([x[iris].mean(), y[iris].mean()]))
        areas.append(float(iris.sum() * scale**2))
    bounds = {}
    for band, (top, bottom) in BANDS.items():
        edges = []
        for row in range(top, bottom):
            ii = min(h - 1, int((row+.5) / scale))
            occupied = np.nonzero(character[ii])[0]
            if not len(occupied):
                raise ValueError(f"Missing figure at {row} in {path}")
            edges.append([occupied.min()*scale, (occupied.max()+1)*scale])
        bounds[band] = np.asarray(edges)
    return np.asarray(centres), np.array(areas), bounds


def compare(reference, path):
    centres, areas, bounds = sample_portrait(path)
    ref_centres, ref_areas, ref_bounds = reference
    return {
        "irisXY": centres.astype(float).round(2).tolist(),
        "irisOffset": np.linalg.norm(centres-ref_centres, axis=1).astype(float).round(2).tolist(),
        "irisAreaRatio": (areas/ref_areas).round(3).tolist(),
        "earSpan": round(float(np.max(bounds["ears"][:,1])-np.min(bounds["ears"][:,0])), 2),
        "outlineMeanAbsoluteOffset": {
            name: round(float(np.abs(values-ref_bounds[name]).mean()), 2) for name,values in bounds.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", nargs="+", type=Path)
    args = parser.parse_args()
    reference = sample_portrait(DRAWING)
    print("r21", json.dumps(compare(reference,DRAWING)))
    framing = None
    for folder in args.captures:
        data = json.loads((folder/"captures.json").read_text(encoding="utf-8"))
        pose = next(c for c in data["cameras"] if c["name"]=="portrait0")
        frame = [data[k] for k in ("chromium","width","height","defaultClip","defaultTimeMs")] + [pose]
        if pose["yaw"] or pose["pitch"] or pose.get("clip") or data["defaultTimeMs"]:
            raise ValueError("Expected the front of the neutral figure at time zero")
        if framing and frame != framing:
            raise ValueError("Mismatched cameras or capture conditions")
        framing = frame
        print(folder.name, json.dumps(compare(reference,folder/"portrait0.png")))


if __name__ == "__main__":
    main()
