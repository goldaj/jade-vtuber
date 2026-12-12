"""Verify planted roots, independent tip bends and the loop in the animated GLB."""
import argparse
import sys
from pathlib import Path

import numpy as np

from glb_accessor import accessor

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motion"))
from bake import Glb


def lock_tips(model, mesh, shapes):
    # Each closed lock crosses the front-paint and underside materials.
    # Weld the exported UV/material seams before following each physical lock.
    flex, neighbours = {}, {}
    for primitive in mesh["primitives"]:
        positions = accessor(model, primitive["attributes"]["POSITION"])
        bends = [accessor(model, primitive["targets"][i]["POSITION"]) for i in shapes]
        ids = [tuple(p) for p in positions]
        for key, fast, slow in zip(ids, *bends):
            flex[key] = (fast, slow)
        for tri in accessor(model, primitive["indices"]).reshape(-1, 3):
            ring = [ids[i] for i in tri]
            for i, vertex in enumerate(ring):
                neighbours.setdefault(vertex, set()).add(ring[(i+1) % 3])
                neighbours[vertex].add(ring[(i+2) % 3])
    moving = {key for key, (fast, slow) in flex.items() if np.any(fast) or np.any(slow)}
    tips = []
    while moving:
        pending = [next(iter(moving))]
        lock = set()
        while pending:
            vertex = pending.pop()
            if vertex not in lock:
                lock.add(vertex)
                pending.extend(neighbours[vertex] - lock)
        moving.difference_update(lock)
        vertices = list(lock)
        positions = np.array(vertices)
        fast, slow = np.array([flex[v] for v in vertices]).transpose(1, 0, 2)
        magnitude = np.linalg.norm(fast + slow, axis=1)
        roots = (np.linalg.norm(fast, axis=1) + np.linalg.norm(slow, axis=1)) < 1e-7
        if not roots.any() or positions[roots, 1].min() < np.quantile(positions[:, 1], .75):
            raise ValueError("A loose lock has no stationary attachment at the forehead")
        end = magnitude.argmax()
        if abs(positions[end, 0]) > .055 or positions[end, 1] > positions[roots, 1].mean() - .015:
            raise ValueError("Fringe flex has escaped the central locks or moved their upper end")
        tips.append((positions[end, 0], fast[end], slow[end]))
    if len(tips) < 3 or not any(x < 0 for x, _, _ in tips) or not any(x > 0 for x, _, _ in tips):
        raise ValueError("Expected distinct loose central tips on both sides")
    shares = [np.linalg.norm(slow)/np.linalg.norm(fast+slow) for _, fast, slow in tips]
    if np.ptp(shares) < .20:
        raise ValueError("The shorter and longer tips follow nearly the same timing")
    return tips


def verify(path):
    model = Glb(path)
    gltf = model.gltf
    node = next(i for i, n in enumerate(gltf["nodes"]) if n.get("name") == "fringe | paint")
    mesh = gltf["meshes"][gltf["nodes"][node]["mesh"]]
    names = mesh["extras"]["targetNames"]
    shapes = [names.index(k) for k in ("fringeFlexQuick", "fringeFlexTrailing")]
    tips = lock_tips(model, mesh, shapes)
    for name in ("Idle", "Playful_A"):
        clip = next(c for c in gltf["animations"] if c["name"] == name)
        channel = next(c for c in clip["channels"] if c["target"] == {"node": node, "path": "weights"})
        sampler = clip["samplers"][channel["sampler"]]
        weights = accessor(model, sampler["output"]).reshape(-1, len(names))[:, shapes]
        if not np.isfinite(weights).all() or np.any(weights.min(axis=0) >= 0) or np.any(weights.max(axis=0) <= 0):
            raise ValueError(f"{name}: both tips must swing in both directions")
        if name == "Idle" and not np.allclose(weights[0], weights[-1], atol=1e-7):
            raise ValueError("Idle tips jump when the animation loops")
        travel = [1000*np.ptp(weights @ np.array([fast[0], slow[0]])) for _, fast, slow in tips]
        print(f"{name}: {len(tips)} anchored locks, lateral tip travel {min(travel):.2f}–{max(travel):.2f} mm")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("animated_glb", type=Path)
    verify(parser.parse_args().animated_glb)
