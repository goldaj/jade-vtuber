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


def slice_triangles(mesh, height):
    """Return each intersection segment and the index of the triangle it crosses."""
    end = np.roll(mesh, -1, axis=1)
    crossed = (mesh[:, :, 1] > height) != (end[:, :, 1] > height)
    first, last = mesh[crossed], end[crossed]
    ratio = (height - first[:, 1]) / (last[:, 1] - first[:, 1])
    lines = (first + ratio[:, None] * (last - first)).reshape(-1, 2, 3)
    return lines, np.flatnonzero(crossed.any(axis=1))


def section(mesh, height):
    """Measure jaw width and depth at X=0 on the same horizontal slice."""
    lines, _ = slice_triangles(mesh, height)
    if not len(lines):
        return None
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


def drawing_scale(parts):
    floor = max(parts[leg]["sections"][-1][0] for leg in ("upperLeg.L", "upperLeg.R"))
    return floor, 1.30 / (floor - parts["fringe"]["sections"][0][0])


def check_chin_ink(model, head, floor, unit):
    """Compare the actual winding of the ink and the skin under the mouth."""
    skin_centres = head.mean(axis=1)
    skin_rows = floor - skin_centres[:, 1] / unit
    front = head[(skin_rows > 936) & (skin_rows < 985) & (abs(skin_centres[:, 0]) < 120 * unit)]
    normals = np.cross(front[:, 1] - front[:, 0], front[:, 2] - front[:, 0])
    anterior = normals[:, 2] > 0
    skin_centres, normals = front[anterior].mean(axis=1), normals[anterior]
    normals /= np.linalg.norm(normals, axis=1)[:, None]

    ink = triangles(model, "Trait du menton et des joues")
    centres = ink.mean(axis=1)
    rows = floor - centres[:, 1] / unit
    ink = ink[(rows > 942) & (rows < 979) & (abs(centres[:, 0]) < 110 * unit)]
    flipped = checked = 0
    for triangle in ink:
        offsets = skin_centres - triangle.mean(axis=0)
        squared_distance = np.sum(offsets**2, axis=1)
        nearest = np.argmin(squared_distance)
        # A nearby anterior face identifies the matching side of the ink shell.
        # Four millimetres includes the outline thickness and the triangle spacing.
        if squared_distance[nearest] > .004**2:
            continue
        normal = np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])
        checked += 1
        # Inverted ink faces inwards. Within 60 degrees of the outward skin
        # normal, a turned-over triangle can paint a stray line on the chin.
        if normal @ normals[nearest] > .5 * np.linalg.norm(normal):
            flipped += 1
    if not checked:
        raise ValueError("Missing front ink below the mouth")
    return flipped, checked


def check_cheek_folds(path):
    """Follow the front skin from the mouth midline outwards on the far cheek.

    At its silhouette the skin may turn away from the camera once. If it
    faces the camera again further out, the surface has an interior occluding
    contour, which can pick up a second ink line beside the mouth.
    """
    model = Glb(path)
    head = triangles(model, "head | paint")
    floor, unit = drawing_scale(json.loads((ROOT / "art/profiles.json").read_bytes())["parts"])
    # Native drawing coordinates around the resting mouth, in its registered GLB frame.
    rows = range(896, 957, 2)
    lo, hi = (floor - rows[-1]) * unit, (floor - rows[0]) * unit
    band = head[(head[:, :, 1].max(axis=1) >= lo) & (head[:, :, 1].min(axis=1) <= hi)]
    normals = np.cross(band[:, 1] - band[:, 0], band[:, 2] - band[:, 0])
    # Only the anterior skin is part of this traverse. Omit the rear shell of the head.
    front = normals[:, 2] > 0
    band, normals = band[front], normals[front]
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    sections = [slice_triangles(band, (floor - row) * unit) for row in rows]
    tangent_tolerance = np.sin(np.radians(1))
    failures = []
    # A mouth can read well at the two original three-quarter angles
    # and still pinch between 55 and 70 degrees on the way to profile.
    cameras = {(35, 0), (40, 12), (55, 12), (40, 28), (62, 14)}
    cameras.update((a, p) for a in range(30, 81, 2) for p in (-15, 0, 10, 20, 30))
    for angle, pitch in sorted(cameras):
        for side in (-1, 1):
            yaw, tilt = np.radians([side * angle, pitch])
            # Eye position of the close mobile portraits in controle-visage-ar.cjs.
            camera = np.array([0, 1.15, .02]) + .38 * np.array([
                np.sin(yaw) * np.cos(tilt), np.sin(tilt), np.cos(yaw) * np.cos(tilt),
            ])
            folded = []
            for row, (segments, indices) in zip(rows, sections):
                points = segments.mean(axis=1)
                distance = -side * points[:, 0] / unit
                # The mouth corner and cheek pad lie within 107 drawing pixels of the midline.
                strip = np.flatnonzero((distance >= 0) & (distance < 107))
                strip = strip[np.argsort(distance[strip])]
                if len(strip) < 3:
                    raise ValueError(f"{path}: missing anterior cheek section at row {row}")
                view = camera - points[strip]
                facing = np.sum(normals[indices[strip]] * view, axis=1) / np.linalg.norm(view, axis=1)
                # Ignore nearly tangent triangles within one degree of the silhouette.
                visible = facing[np.abs(facing) > tangent_tolerance] > 0
                if not visible.size:
                    raise ValueError(f"{path}: whole cheek is tangent at row {row}, yaw {side * angle:+}")
                if np.any(~visible[:-1] & visible[1:]):
                    folded.append(row)
            if folded:
                failures.append(f"yaw {side * angle:+}, pitch {pitch}: fold at {folded}")
    print(f"{path.name}: {len(rows)} cheek sections, {2*len(cameras)} views, {len(failures)} folded views")
    flipped, checked = check_chin_ink(model, head, floor, unit)
    print(f"{path.name}: {flipped}/{checked} inverted-outline triangles turned outwards on the chin")
    if flipped:
        failures.append(f"{flipped} outward ink triangles below the mouth")
    if failures:
        raise ValueError("Far cheek or chin contour failed. " + " | ".join(failures))


def measure(path):
    model = Glb(path)
    head, neck = (triangles(model, f"{part} | paint") for part in ("head", "neck"))
    profile = json.loads((ROOT / "art/profiles.json").read_bytes())
    parts = profile["parts"]
    floor, unit = drawing_scale(parts)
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
    parser.add_argument("--check-cheeks", action="store_true", help=check_cheek_folds.__doc__)
    args = parser.parse_args()
    if args.check_cheeks:
        for path in args.models:
            check_cheek_folds(path)
    else:
        print(json.dumps({str(path): measure(path) for path in args.models}, indent=2))
