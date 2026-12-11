"""Check iris clearance during the Sad_A combination of down-gaze and partial blink.

Run on the animated GLB. A frontal ray through a blue vertex should meet the
iris before the skin. An independent eyelid may cover it during animation.
"""
import argparse
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motion"))
from bake import Glb


def accessor(model, index):
    a = model.gltf["accessors"][index]
    widths = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}
    types = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
    dtype, width = np.dtype(types[a["componentType"]]), widths[a["type"]]
    def offset(descriptor):
        view = model.gltf["bufferViews"][descriptor["bufferView"]]
        return view.get("byteOffset", 0) + descriptor.get("byteOffset", 0)
    if "bufferView" in a:
        stride = model.gltf["bufferViews"][a["bufferView"]].get("byteStride", width * dtype.itemsize)
        data = np.ndarray((a["count"], width), dtype, model.binary, offset(a),
                          strides=(stride, dtype.itemsize))
    else:
        data = np.zeros((a["count"], width), dtype)
    if "sparse" in a:
        s = a["sparse"]
        keys = np.frombuffer(model.binary, types[s["indices"]["componentType"]], s["count"], offset(s["indices"]))
        values = np.frombuffer(model.binary, dtype, s["count"] * width, offset(s["values"]))
        data = data.copy()
        data[keys] = values.reshape(-1, width)
    return data


def painted_iris(model, node_id, clip):
    gltf = model.gltf
    mesh = gltf["meshes"][gltf["nodes"][node_id]["mesh"]]
    primitive, = mesh["primitives"]
    channel = next(c for c in clip["channels"] if c["target"] == {"node": node_id, "path": "weights"})
    sampler = clip["samplers"][channel["sampler"]]
    times = accessor(model, sampler["input"]).ravel()
    frame = int(np.argmin(abs(times - 2/3)))
    if abs(times[frame] - 2/3) > .01:
        raise ValueError("Sad_A lacks the keyed down-gaze and partial blink at 0.667 s")
    weights = accessor(model, sampler["output"]).reshape(len(times), -1)[frame]
    points = accessor(model, primitive["attributes"]["POSITION"]).astype(float)
    for weight, target in zip(weights, primitive["targets"]):
        points += weight * accessor(model, target["POSITION"])
    material = gltf["materials"][primitive["material"]]
    texture = material["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    image = gltf["images"][gltf["textures"][texture]["source"]]
    view = gltf["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    with Image.open(io.BytesIO(model.binary[start:start+view["byteLength"]])) as atlas:
        uv = accessor(model, primitive["attributes"]["TEXCOORD_0"])
        x, y = np.floor(uv * atlas.size).astype(int).T
        r, _, b, alpha = np.asarray(atlas.convert("RGBA"), dtype=int)[y, x].T
    return points[(alpha > 156) & (b-r > 45) & (b > 80)]


def minimum_clearance(points, skin):
    # Intersect the actual exported triangles, including their interpolation
    # across the eyelid. Select the most anterior hit if a ray crosses twice.
    low, high = skin.min(axis=1), skin.max(axis=1)
    a, b, c = skin.transpose(1, 0, 2)
    ab, ac = b-a, c-a
    area = ab[:,0]*ac[:,1] - ab[:,1]*ac[:,0]
    gaps = []
    for x, y, z in points:
        keep = (low[:,0] <= x) & (x <= high[:,0]) & (low[:,1] <= y) & (y <= high[:,1]) & (abs(area) > 1e-14)
        dx, dy = x-a[keep,0], y-a[keep,1]
        u = (dx*ac[keep,1] - dy*ac[keep,0]) / area[keep]
        v = (ab[keep,0]*dy - ab[keep,1]*dx) / area[keep]
        inside = (u >= -1e-5) & (v >= -1e-5) & (u+v <= 1.00001)
        if not inside.any():
            raise ValueError("Blue iris sample outside the projected skin")
        gaps.append(z - (a[keep,2] + u*ab[keep,2] + v*ac[keep,2])[inside].max())
    return min(gaps) * 1000


def verify(path):
    model = Glb(path)
    gltf = model.gltf
    nodes = {node["name"]: i for i, node in enumerate(gltf["nodes"])}
    head = gltf["meshes"][gltf["nodes"][nodes["head | paint"]]["mesh"]]["primitives"][0]
    skin = accessor(model, head["attributes"]["POSITION"])[accessor(model, head["indices"]).reshape(-1, 3)].astype(float)
    clip = next(c for c in gltf["animations"] if c["name"] == "Sad_A")
    for side in ("L", "R"):
        points = painted_iris(model, nodes[f"iris.{side} | paint"], clip)
        if not len(points):
            raise ValueError(f"{side}: iris paint missing")
        gap = minimum_clearance(points, skin)
        print(f"Sad_A 0.667 s, {side}: {len(points)} blue samples, minimum clearance {gap:.3f} mm")
        if gap < -.10:
            raise ValueError(f"{side}: the face surface cuts into the painted iris")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("animated_glb", type=Path)
    verify(parser.parse_args().animated_glb)
