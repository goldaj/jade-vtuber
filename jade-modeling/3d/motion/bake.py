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

from retarget import bind
from face_accents import apply_face_accent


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
    if face_accents:
        for time, sample in zip(times, samples):
            apply_face_accent(name, time, sample)
            active.update(sample)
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
    extras = {"motion3": reference, "sha256": hashlib.sha256(content).hexdigest(),
              "duration": duration, "fps": fps, "loop": meta["Loop"], "mapped": sorted(supported.intersection(curves)),
              "faceAccents": sorted(supported - curves.keys()),
              "unmapped": sorted(curves.keys()-supported)}
    return {"name": name, "samplers": samplers, "channels": channels, "extras": extras}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("neutral", type=Path, help="neutral GLB exported from Jade's Blender source")
    parser.add_argument("output", type=Path, help="animated GLB in an existing output directory")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--native-only", action="store_true", help="omit mobile-only face details")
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
    model.save(args.output)


if __name__ == "__main__":
    main()
