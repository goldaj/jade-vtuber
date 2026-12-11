"""Compare Jade's neutral GLB jaw with the front Live2D paint at registered heights.

The signed centre-plane interval runs from the front of the neck to the rear
of the jaw. A positive value measures intervening air. Dimensions are measured
on the neutral exported skin, without hair or ink outlines.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "motion"))
from bake import Glb


def accessor(model, index):
    a = model.gltf["accessors"][index]
    view = model.gltf["bufferViews"][a["bufferView"]]
    dtype = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
    width = {"SCALAR": 1, "VEC3": 3}[a["type"]]
    stride = view.get("byteStride", width * dtype.itemsize)
    return np.ndarray((a["count"], width), dtype, model.binary,
                      view.get("byteOffset", 0) + a.get("byteOffset", 0),
                      strides=(stride, dtype.itemsize))


def triangles(model, node_name):
    node = next(n for n in model.gltf["nodes"] if n.get("name") == node_name)
    if {"matrix", "scale", "translation", "rotation"} & node.keys():
        raise ValueError(f"{node_name} uses a local transform outside the drawing registration")
    result = []
    for primitive in model.gltf["meshes"][node["mesh"]]["primitives"]:
        points = accessor(model, primitive["attributes"]["POSITION"])
        indices = accessor(model, primitive["indices"]).reshape(-1, 3)
        result.append(points[indices])
    return np.concatenate(result).astype(np.float64)


def section(mesh, height):
    """Intersect triangles with the height plane, then intersect those lines with X=0."""
    end = np.roll(mesh, -1, axis=1)
    crossed = (mesh[:, :, 1] > height) != (end[:, :, 1] > height)
    first, last = mesh[crossed], end[crossed]
    if not len(first):
        return None
    ratio = (height - first[:, 1]) / (last[:, 1] - first[:, 1])
    lines = (first + ratio[:, None] * (last - first)).reshape(-1, 2, 3)
    x = lines[:, :, 0]
    central = lines[(x[:, 0] > 0) != (x[:, 1] > 0)]
    oblique = np.deg2rad(35)
    oblique_x = x * np.cos(oblique) + lines[:, :, 2] * np.sin(oblique)
    section_data = {"width": np.ptp(x), "width_35": np.ptp(oblique_x)}
    if len(central):
        a, b = central[:, 0], central[:, 1]
        central_z = a[:, 2] - a[:, 0] * (b[:, 2] - a[:, 2]) / (b[:, 0] - a[:, 0])
        section_data.update(rear=central_z.min(), front=central_z.max())
    return section_data


def gap_mm(jaw, neck):
    if "rear" in jaw and neck and "front" in neck:
        return round(1000 * (jaw["rear"] - neck["front"]), 2)
    return None


def measure(path):
    model = Glb(path)
    head, neck = (triangles(model, f"{part} | paint") for part in ("head", "neck"))
    profile = json.loads((ROOT / "art/profiles.json").read_bytes())
    parts = profile["parts"]
    floor = max(parts[leg]["sections"][-1][0] for leg in ("upperLeg.L", "upperLeg.R"))
    unit = 1.30 / (floor - parts["fringe"]["sections"][0][0])
    scale = profile["artScale"]
    ax, ay, width, height = parts["head"]["atlas"]
    with Image.open(ROOT / "art/paint.png") as atlas:
        alpha = np.asarray(atlas.crop((ax, ay, ax + width, ay + height)).getchannel("A"))
    top = parts["head"]["crop"][1]
    def reference(row):
        pixels = np.flatnonzero(alpha[row] >= 100)
        return (int(pixels[-1] - pixels[0]) + 1) / scale if len(pixels) else 0

    measurements = []
    for landmark in (850, 900, 925, 950, 975, 990, 1005, 1015, 1020):
        row = round((landmark - top) * scale - .5)
        y = top + (row + .5) / scale
        height_metres = (floor - y) * unit
        jaw = section(head, height_metres) or {}
        measurements.append({
            "row_drawing_px": round(y, 2),
            "reference_width_px": round(reference(row), 2),
            "mesh_width_px": round(jaw.get("width", 0) / unit, 2),
            "mesh_width_at_35deg_mm": round(jaw.get("width_35", 0) * 1000, 2),
            "midline_jaw_depth_mm": round(1000 * (jaw.get("front", 0) - jaw.get("rear", 0)), 2),
            "midline_jaw_neck_gap_mm": gap_mm(jaw, section(neck, height_metres)),
        })
    lips = 925
    mesh_chin = floor - head[:, :, 1].min() / unit
    source_chin = top + (np.flatnonzero((alpha >= 100).any(axis=1))[-1] + .5) / scale
    relative = []
    for fraction in (0, .25, .50, .75, .90):
        mesh_row = lips + fraction * (mesh_chin - lips)
        source_row = lips + fraction * (source_chin - lips)
        scanline = round((source_row - top) * scale - .5)
        height_metres = (floor - mesh_row) * unit
        jaw = section(head, height_metres)
        relative.append({
            "mouth_to_chin_fraction": fraction,
            "reference_width_px": round(reference(scanline), 2),
            "mesh_width_px": round(jaw["width"] / unit, 2),
            "midline_jaw_neck_gap_mm": gap_mm(jaw, section(neck, height_metres)),
        })
    return {"mesh_chin_row_px": round(mesh_chin, 2), "reference_chin_row_px": round(source_chin, 2),
            "fixed_height": measurements, "relative_height": relative}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps({str(path): measure(path) for path in args.models}, indent=2))
