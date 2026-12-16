"""Bake the r21 mobile manifest into a separate animated Jade GLB (Python 3.10+)."""
import argparse
import bisect
import hashlib
import json
import math
import os
import struct
import tempfile
from pathlib import Path

from retarget import BONES, bind
from face_accents import apply_face_accent
from mobile_face import detail_curves, ear_response, mobile_face


MODEL_DIR = Path(__file__).resolve().parents[2]
MANIFEST = (MODEL_DIR / "assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1"
            / "Jade_r21_v45/Jade_r21_mobile.model3.json")


class Curve:
    """Linear and restricted cubic segments, as authored in Jade's r21 clips."""

    def __init__(self, curve, restricted):
        data = curve["Segments"]
        self.times = [data[0]]
        self.values = [data[1]]
        self.handles = []
        index = 2
        while index < len(data):
            kind = data[index]
            if kind not in (0, 1):
                raise ValueError(f"{curve['Id']}: unsupported Cubism segment {kind}; export linear or restricted cubic")
            end = index + (7 if kind == 1 else 3)
            if end > len(data):
                raise ValueError(f"{curve['Id']}: truncated segment")
            t, v = data[end-2:end]
            previous = self.times[-1]
            if t <= previous:
                raise ValueError(f"{curve['Id']}: keys out of order")
            handles = None
            if kind == 1:
                delta = (t - previous) / 3
                if (not restricted or abs(data[index+1] - previous - delta) > 2e-6
                        or abs(data[index+3] - t + delta) > 2e-6):
                    raise ValueError(f"{curve['Id']}: unrestricted Bezier requires time inversion")
                handles = (data[index+2], data[index+4])
            self.times.append(t)
            self.values.append(v)
            self.handles.append(handles)
            index = end

    def sample(self, time):
        index = bisect.bisect_right(self.times, time) - 1
        if index < 0:
            return self.values[0]
        if index >= len(self.handles):
            return self.values[-1]
        u = (time - self.times[index]) / (self.times[index+1] - self.times[index])
        a, b = self.values[index:index+2]
        handles = self.handles[index]
        if handles is None:
            return (1-u)*a + u*b
        c, d = handles
        return (1-u)**3*a + 3*(1-u)**2*u*c + 3*(1-u)*u**2*d + u**3*b


class Glb:
    """Append animation data to Blender's single-buffer GLB without re-encoding its meshes or textures."""

    def __init__(self, source):
        data = source.read_bytes()
        if len(data) < 28 or struct.unpack_from("<4sII", data) != (b"glTF", 2, len(data)):
            raise ValueError("Expected a complete glTF 2.0 binary (hydrate Git LFS assets first)")
        size, kind = struct.unpack_from("<I4s", data, 12)
        if kind != b"JSON":
            raise ValueError("Missing glTF JSON chunk")
        self.gltf = json.loads(data[20:20+size])
        offset = 20 + size
        length, kind = struct.unpack_from("<I4s", data, offset)
        buffers = self.gltf.get("buffers", [])
        if (kind != b"BIN\0" or offset + 8 + length != len(data) or len(buffers) != 1
                or "uri" in buffers[0] or not 0 <= length - buffers[0]["byteLength"] <= 3):
            raise ValueError("Expected one embedded glTF buffer and no trailing chunks")
        self.binary = bytearray(data[offset+8:])

    def accessor(self, kind, rows, bounds=False):
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[kind]
        values = [value for row in rows for value in row]
        count, partial = divmod(len(values), width)
        if partial or not count or not all(math.isfinite(x) for x in values):
            raise ValueError("Invalid glTF animation samples")
        start = len(self.binary)
        self.binary.extend(struct.pack(f"<{len(values)}f", *values))
        views = self.gltf["bufferViews"]
        views.append({"buffer": 0, "byteOffset": start, "byteLength": len(self.binary) - start})
        accessor = {"bufferView": len(views)-1, "componentType": 5126, "count": count, "type": kind}
        if bounds:
            accessor.update(min=[min(values)], max=[max(values)])
        accessors = self.gltf["accessors"]
        accessors.append(accessor)
        return len(accessors)-1

    def save(self, output):
        self.gltf["buffers"][0]["byteLength"] = len(self.binary)
        manifest = json.dumps(self.gltf, separators=(",", ":"), allow_nan=False).encode()
        manifest += b" " * (-len(manifest) % 4)
        header = struct.pack("<4sIII4s", b"glTF", 2, 28+len(manifest)+len(self.binary), len(manifest), b"JSON")
        with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as f:
            temporary = Path(f.name)
        try:
            with temporary.open("wb") as stream:
                stream.write(header)
                stream.write(manifest)
                stream.write(struct.pack("<I4s", len(self.binary), b"BIN\0"))
                stream.write(self.binary)
            os.replace(temporary, output)
        finally:
            temporary.unlink(missing_ok=True)


FIXED_SUPPORT = {"ParamJadeWeightShift", "ParamJadeLegRelaxL", "ParamJadeLegRelaxR"}
BREATH_CHANNELS = {"breathAbdomen", "breathRibs", "breathShoulders", "breathNeck",
                   "breathHair", "breathTip"}


def standing_breath(times, samples, curve):
    """Keep r21's seven distinct breaths. Delay the ribs, shoulders and neck."""
    duration = times[-1]

    def level(t):
        # 0.08 and 0.65 are r21's lowest trough and highest peak, respectively.
        return min(1., max(0., (curve.sample(t % duration) - .08) / .57))

    for t, frame in zip(times, samples):
        for key in FIXED_SUPPORT:
            frame.pop(key, None)
        if "ParamJadeIdleLean" in frame:
            frame["ParamJadeIdleLean"] *= .24
        frame["breathAbdomen"] = level(t)
        frame["breathRibs"] = level(t - .14)
        shoulders = level(t - .24)
        frame["breathShoulders"] = shoulders
        frame["ParamBreath"] = shoulders
        # Most of the shoulder lift stops at the neck. The head follows
        # a little later, with no change to the scale or to the eye rig.
        frame["breathNeck"] = level(t - .34)
        frame["breathHair"] = level(t - .31)
        frame["breathTip"] = level(t - .47)

    # Mobile r21 adds a damped ear response after Cubism. Pre-roll one
    # period so we are already on the periodic solution at frame zero.
    rest, ears = ear_response()
    dt = times[1] - times[0]
    for ear in ears:
        alpha = -math.expm1(-1000 * dt / ear["delayMs"])
        value = rest
        raw = [curve.sample(t) for t in times[:-1]]
        for x in raw:
            value += (x - value) * alpha
        for frame, x in zip(samples[:-1], raw):
            value += (x - value) * alpha
            frame[ear["id"]] = (value - rest) * ear["gain"]
        samples[-1][ear["id"]] = samples[0][ear["id"]]


def fringe_follow(times, samples, loop):
    """Bake the lag of short and long fringe tips behind the moving head."""
    # Yaw sweeps the frontal locks sideways. Head roll and the authored idle
    # lean move the forehead in the same direction in Jade's bone convention.
    lateral = {key: yaw-roll for bone in ("head", "chest")
               for key, (_, yaw, roll) in BONES[(bone, "rotation")].items()}
    drive = [sum(weight*s.get(key, 0) for key, weight in lateral.items()) for s in samples]
    if max(drive) - min(drive) < 1e-8:
        # A face-only gesture should leave the running Idle fringe unbound.
        return False
    duration = times[-1]

    def at(t):
        t = t % duration if loop else max(0, min(duration, t))
        i = min(len(times)-2, bisect.bisect_right(times, t)-1)
        ratio = (t-times[i])/(times[i+1]-times[i])
        return drive[i] + ratio*(drive[i+1]-drive[i])

    for t, sample in zip(times, samples):
        # A non-looping clip settles before the hand-off to Idle. Sampling the
        # previous cycle gives the long Idle loop the same lead-in at both ends.
        settle = 1 if loop else min(1., (duration-t)/.12)
        for key, delay in (("fringeFlexQuick", .065), ("fringeFlexTrailing", .135)):
            previous = (at(t-.75*delay) + at(t-1.25*delay)) / 2
            sample[key] = max(-1., min(1., (previous-at(t)) / 6)) * settle
    if loop:
        for key in ("fringeFlexQuick", "fringeFlexTrailing"):
            samples[-1][key] = samples[0][key]
    return True


def bake_clip(model, tracks, name, reference, content, face_accents=True):
    motion = json.loads(content)
    if motion["Version"] != 3:
        raise ValueError(f"{name}: expected motion3")
    meta = motion["Meta"]
    curves = {}
    for curve in motion["Curves"]:
        if curve["Target"] != "Parameter" or curve["Id"] in curves:
            raise ValueError(f"{name}: expected unique parameter curves")
        curves[curve["Id"]] = Curve(curve, meta.get("AreBeziersRestricted", False))
    duration, fps = meta["Duration"], meta["Fps"]
    if not (math.isfinite(duration) and duration > 0 and math.isfinite(fps) and fps > 0):
        raise ValueError(f"{name}: invalid motion duration or frame rate")
    # Keep the exact end time even for authored clips ending between two frames.
    times = [i/fps for i in range(math.ceil(duration*fps)) if i/fps < duration-1e-7] + [duration]
    samples = [{key: curve.sample(t) for key, curve in curves.items()} for t in times]
    active = set(curves)
    held = set()
    if face_accents:
        if name == "Idle" and "ParamBreath" in curves and meta["Loop"]:
            standing_breath(times, samples, curves["ParamBreath"])
            held = active.intersection(FIXED_SUPPORT)
            active.difference_update(held)
        for time, sample in zip(times, samples):
            apply_face_accent(name, time, sample)
            active.update(sample)
        if (any("fringeFlexQuick" in track.parameters for track in tracks)
                and fringe_follow(times, samples, meta["Loop"])):
            active.update(("fringeFlexQuick", "fringeFlexTrailing"))
    samplers, channels, supported = [], [], set()
    time_accessor = None
    for track in tracks:
        inputs = track.parameters.intersection(active)
        if not inputs:
            continue
        supported.update(inputs)
        rows = [track.sample(sample) for sample in samples]
        if time_accessor is None:
            time_accessor = model.accessor("SCALAR", [(t,) for t in times], bounds=True)
        kind = {"weights": "SCALAR", "translation": "VEC3", "rotation": "VEC4", "scale": "VEC3"}[track.path]
        output = model.accessor(kind, rows)
        channels.append({"sampler": len(samplers), "target": {"node": track.node, "path": track.path}})
        samplers.append({"input": time_accessor, "output": output, "interpolation": "LINEAR"})
    if not channels:
        raise ValueError(f"{name}: no bound rig controls for {sorted(curves)}")
    breathing = BREATH_CHANNELS.copy()
    if name == "Idle":
        breathing.update(("ParamJadeEarFollowL", "ParamJadeEarFollowR"))
    extras = {"motion3": reference, "sha256": hashlib.sha256(content).hexdigest(),
              "duration": duration, "fps": fps, "loop": meta["Loop"], "mapped": sorted(supported.intersection(curves)),
              "faceAccents": sorted(supported - curves.keys() - breathing - {"fringeFlexQuick", "fringeFlexTrailing"}),
              "unmapped": sorted(curves.keys() - supported - held)}
    if face_accents and name != "Idle":
        _, upper, destination = mobile_face(name)
        extras["heldFace"] = destination
        details = {key: keys[-1][1] for key, keys in detail_curves(name).items() if key != "restOpening"}
        if details:
            extras["heldDetails"] = details
        if upper:
            extras["mouthFormTravel"] = upper["mouthAtFullOpen"] - upper["mouth"]
    if held:
        extras["heldAtRest"] = sorted(held)
        extras["breathing"] = sorted(supported.intersection(breathing))
    fringe = supported.intersection(("fringeFlexQuick", "fringeFlexTrailing"))
    if fringe:
        extras["fringeFollow"] = sorted(fringe)
    return {"name": name, "samplers": samplers, "channels": channels, "extras": extras}


def place_skin_roots(gltf):
    """Make each skinned mesh a scene root alongside the untransformed rig.

    Blender parents Jade's meshes and joints to the armature. glTF skinning
    uses the joint transforms only. Lift the mesh nodes without changing
    any indices, skin bindings, morph tracks or geometry. Leave custom
    hierarchies with transforms or animated parents entirely alone.
    """
    if len(gltf.get("scenes", [])) != 1:
        return
    scene = gltf["scenes"][0]
    nodes = gltf["nodes"]
    roots = scene.get("nodes", [])
    if len(roots) != 1:
        return
    index = roots[0]
    rig = nodes[index]
    if rig.get("name") != "Jade rig" or set(rig) != {"name", "children"}:
        return
    for clip in gltf.get("animations", []):
        if any(c["target"].get("node") == index for c in clip["channels"]):
            return
    children = rig["children"]
    skins = [i for i in children if "skin" in nodes[i]]
    if any(set(nodes[i]) - {"name", "skin", "mesh"} for i in skins):
        return
    rig["children"] = [i for i in children if i not in skins]
    scene["nodes"] = [*skins, index]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("neutral", type=Path, help="neutral GLB exported from Jade's Blender source")
    parser.add_argument("output", type=Path, help="animated GLB in an existing output directory")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--native-only", action="store_true",
                        help="replay authored curves, including weight shifts, without derived face, hair or cloth motion")
    args = parser.parse_args()
    if args.neutral.resolve() == args.output.resolve():
        parser.error("Choose a separate output path to preserve the neutral export.")
    manifest = json.loads(args.manifest.read_bytes())
    model = Glb(args.neutral)
    model.gltf["asset"].setdefault("extras", {})["jadeStatus"] = "provisional"
    tracks = bind(model.gltf)
    clips = model.gltf.setdefault("animations", [])
    for group, files in manifest["FileReferences"]["Motions"].items():
        if len(files) != (1 if group == "Idle" else 2):
            raise ValueError(f"Unexpected clip count for {group}")
        for i, file in enumerate(files):
            name = group if group == "Idle" else f"{group}_{'AB'[i]}"
            if any(clip.get("name") == name for clip in clips):
                raise ValueError(f"Clip {name} already exists. Start with the neutral export.")
            reference = file["File"]
            clip = bake_clip(model, tracks, name, reference, (args.manifest.parent / reference).read_bytes(),
                             face_accents=not args.native_only)
            clips.append(clip)
            print(f"{name:15} {len(clip['channels']):2} tracks; pending: {', '.join(clip['extras']['unmapped'])}")
    place_skin_roots(model.gltf)
    model.save(args.output)


if __name__ == "__main__":
    main()
