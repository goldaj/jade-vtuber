"""Verify planted ankles and the direction/timing of the r21 wink in an animated Jade GLB."""
import argparse
import math
import struct
from pathlib import Path

from bake import Glb
from retarget import bind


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


def verify(path, complete=False):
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
                       component("scale", (1, 1, 1)))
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


    if complete:
        verify_complete_rig(model, clips)


def verify_complete_rig(model, clips):
    nodes = model.gltf["nodes"]
    meshes = model.gltf["meshes"]
    scene = model.gltf["scenes"][model.gltf.get("scene", 0)]
    roots = set(scene["nodes"])
    for index, node in enumerate(nodes):
        if "skin" in node and index not in roots:
            raise ValueError(f"Skinned mesh must be a scene root: {node.get('name', index)}")
    weight_tracks = {}
    for track in bind(model.gltf):
        if track.path == "weights":
            mesh = meshes[nodes[track.node]["mesh"]]
            names = mesh["extras"]["targetNames"]
            weight_tracks[track.node] = (track, names)

    def near(actual, expected):
        if not math.isclose(actual, expected, abs_tol=1e-5):
            raise ValueError(f"Expected {expected}, found {actual}")

    def check_targets(values, expected):
        found = set()
        for track, names in weight_tracks.values():
            weights = dict(zip(names, track.sample(values)))
            for key, target in expected.items():
                if key in weights:
                    near(weights[key], target)
                    found.add(key)
        if found != expected.keys():
            raise ValueError(f"Missing morphs: {expected.keys() - found}")

    check_targets({"ParamEyeBallX": .7, "ParamEyeBallY": -.4},
                  {"gazeRight": .7, "gazeLeft": 0, "gazeDown": .4, "gazeUp": 0})
    check_targets({"ParamEyeBallX": -.6, "ParamEyeBallY": .3},
                  {"gazeRight": 0, "gazeLeft": .6, "gazeDown": 0, "gazeUp": .3})
    check_targets({"ParamJadeRefusalLidL": .45, "ParamEyeROpen": .25},
                  {"refusalLeft": .45, "refusalRight": 0, "blinkLeft": 0, "blinkRight": .75})
    check_targets({"ParamJadeRefusalLidR": .65, "ParamEyeLOpen": .30},
                  {"refusalLeft": 0, "refusalRight": .65, "blinkLeft": .70, "blinkRight": 0})
    check_targets({"ParamMouthForm": -.8, "ParamMouthOpenY": .5},
                  {"mouthSmile": 0, "mouthOpen": .47})
    check_targets({"ParamJadeHairBangCenterL": .6, "ParamJadeHairBangCenterR": -.7,
                   "ParamJadeHairAhoge": -.25, "ParamJadeHairBackTips": .40},
                  {"hairCenterLeftPositive": .6, "hairCenterLeftNegative": 0,
                   "hairCenterRightPositive": 0, "hairCenterRightNegative": .7,
                   "hairAhogePositive": 0, "hairAhogeNegative": .25,
                   "hairBackTipsPositive": .40, "hairBackTipsNegative": 0})
    for track, names in weight_tracks.values():
        if "mouthRestHide" in names:
            closed = dict(zip(names, track.sample({"ParamMouthForm": -.8})))
            near(closed["mouthFrown"], .8)
            near(closed["mouthSmile"], 0)
            smile = dict(zip(names, track.sample({"ParamMouthForm": .6})))
            near(smile["mouthFrown"], 0)
            near(smile["mouthSmile"], .6)
            values = {"ParamMouthForm": .8, "ParamMouthOpenY": .045, "mouthQuietLine": 1}
            weights = dict(zip(names, track.sample(values)))
            near(weights["mouthRestHide"], .5)
            near(weights["mouthSmile"], .4)
            near(weights["mouthQuietLine"], .5)
            fully_open = dict(zip(names, track.sample({**values, "ParamMouthOpenY": .5})))
            near(fully_open["mouthRestHide"], 1)
            near(fully_open["mouthSmile"], 0)
        if "mouthOpen" in names:
            for aperture, height, seal in ((0,0,1), (.045,.0348,.5), (.09,.0696,0), (.12,.0928,0), (.15,.116,0), (.25,.205,0)):
                small = dict(zip(names, track.sample({"ParamMouthOpenY": aperture,
                    "ParamMouthForm": -.8, "mouthQuietLine": 1})))
                near(small["mouthOpen"], height)
                near(small["mouthSealFrown"], .8*seal)
                near(small["mouthSealQuiet"], seal)
                near(small["mouthSealSmile"], 0)
            for aperture, expected in ((0, 0), (.5, .67), (1, 1)):
                controls = {"ParamMouthForm": -.8, "ParamMouthOpenY": aperture}
                weights = dict(zip(names, track.sample(controls)))
                near(weights["mouthFrown"], .8*expected)

    # Validate that the binary GLB output carries the independent iris easing and face timing.
    def baked_weight(clip, time, target, side=None):
        times, tracks = clip_tracks(model, clips[clip])
        frame = min(range(len(times)), key=lambda index: abs(times[index] - time))
        for index, (_, names) in weight_tracks.items():
            if target not in names or (side and "blink" + side not in names):
                continue
            rows = tracks.get((index, "weights"))
            if rows is not None:
                return rows[frame * len(names) + names.index(target)][0]
        raise ValueError(f"No baked morph {target} in {clip}")

    near(baked_weight("Surprised_A", .30, "mouthRound"), 1)
    near(baked_weight("Surprised_A", .30, "irisSmall", "Left"), 1)
    near(baked_weight("Surprised_A", .30, "irisSmall", "Right"), 1)
    near(baked_weight("Surprised_B", .30, "mouthQuietLine"), 1)
    if not .90 < baked_weight("Sad_B", 1.07, "tearGlint") <= 1:
        raise ValueError("Sad_B lacks the timed left lower-lid glint")
    times, tracks = clip_tracks(model, clips["Excited_B"])
    head = next(i for i, node in enumerate(nodes) if node.get("name") == "head")
    frame = min(range(len(times)), key=lambda index: abs(times[index] - .68))
    if tracks[head, "scale"][frame][0] / nodes[head].get("scale", [1])[0] < 1.035:
        raise ValueError("Excited_B lacks the forward face scale accent")
    unmapped = {key for clip in clips.values() for key in clip["extras"]["unmapped"]}
    mapped = {key for clip in clips.values() for key in clip["extras"]["mapped"]}
    held = set(clips["Idle"]["extras"].get("heldAtRest", ()))
    if held and held != {"ParamJadeWeightShift", "ParamJadeLegRelaxL", "ParamJadeLegRelaxR"}:
        raise ValueError(f"Unexpected support controls held at rest: {sorted(held)}")
    if unmapped or len(mapped | held) < 30:
        raise ValueError(f"Incomplete native curve coverage: {len(mapped)} mapped, {sorted(unmapped)}")
    print(f"{len(mapped)} native parameters animated, {len(held)} held at rest, facial aliases and baked peaks checked")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("animated_glb", type=Path)
    parser.add_argument("--complete", action="store_true", help="also check full r21 mapping and face accents")
    args = parser.parse_args()
    verify(args.animated_glb, args.complete)
