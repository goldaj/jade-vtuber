"""Verify planted ankles and the direction/timing of the r21 wink in an animated Jade GLB."""
import argparse
import math
import struct
from pathlib import Path

from bake import Glb


def matrix(t, q, scale):
    x, y, z, w = q
    r = [(1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)),
         (2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)),
         (2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y))]
    return [tuple(v*s for v, s in zip(row, scale)) + (offset,) for row, offset in zip(r, t)] + [(0, 0, 0, 1)]


def multiply(a, b):
    return [[sum(x*y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def samples(model, index):
    a = model.gltf["accessors"][index]
    b = model.gltf["bufferViews"][a["bufferView"]]
    width = {"SCALAR":1, "VEC3":3, "VEC4":4}[a["type"]]
    offset = a.get("byteOffset", 0) + b.get("byteOffset", 0)
    return list(struct.iter_unpack(f"<{width}f", model.binary[offset:offset+4*width*a["count"]]))


def clip_tracks(model, clip):
    poses, times = {}, []
    for channel in clip["channels"]:
        target = channel["target"]
        sampler = clip["samplers"][channel["sampler"]]
        frame_times = samples(model, sampler["input"])
        if times and frame_times != times:
            raise ValueError("Expected synchronised sampled tracks")
        times = frame_times
        poses[target["node"], target["path"]] = samples(model, sampler["output"])
    return [row[0] for row in times], poses


def verify(path):
    model = Glb(path)
    nodes = model.gltf["nodes"]
    parents = {child: i for i, n in enumerate(nodes) for child in n.get("children", [])}
    ids = {n.get("name"): i for i, n in enumerate(nodes)}
    clips = {c["name"]: c for c in model.gltf["animations"]}

    def world(index, tracks, frame):
        n = nodes[index]

        def component(key, neutral):
            rows = tracks.get((index, key))
            return rows[frame] if rows is not None else n.get(key, neutral)

        local = matrix(component("translation", (0, 0, 0)), component("rotation", (0, 0, 0, 1)),
                       n.get("scale", (1, 1, 1)))
        return multiply(world(parents[index], tracks, frame), local) if index in parents else local

    times, idle = clip_tracks(model, clips["Idle"])
    if len(times) < 2 or abs(times[-1]-36) > 1e-4:
        raise ValueError("Unexpected duration of the standing idle")
    worst_distance, worst_basis = 0.0, 0.0
    for side in ("L", "R"):
        i = ids[f"foot.{side}"]
        base = world(i, {}, 0)
        for frame in range(len(times)):
            pose = world(i, idle, frame)
            worst_distance = max(worst_distance, math.dist([row[3] for row in pose[:3]], [row[3] for row in base[:3]]))
            worst_basis = max(worst_basis, max(abs(pose[j][k]-base[j][k]) for j in range(3) for k in range(3)))
    if worst_distance > .0001 or worst_basis > .0001:
        raise ValueError(f"Foot no longer planted: {worst_distance} m, basis error {worst_basis}")
    print(f"Idle, {len(times)} samples, maximum ankle drift {worst_distance*1000:.6f} mm, basis error {worst_basis:.2g}")

    times, wink = clip_tracks(model, clips["Playful_A"])
    frame = min(range(len(times)), key=lambda f: abs(times[f]-.4))
    i = ids["head"]
    base, peak = world(i, {}, 0), world(i, wink, frame)
    # First column of R_pose * transpose(R_rest) is the rotated frontal X direction.
    direction = [sum(peak[j][k]*base[0][k] for k in range(3)) for j in range(3)]
    roll = math.degrees(math.atan2(direction[1], direction[0]))
    if not -3.85 < roll < -3.55:
        raise ValueError(f"Playful_A frontal roll at 400 ms: {roll} degrees")
    print(f"Playful_A, frontal head roll at {times[frame]:.3f} s: {roll:.3f} degrees")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("animated_glb", type=Path)
    verify(parser.parse_args().animated_glb)
