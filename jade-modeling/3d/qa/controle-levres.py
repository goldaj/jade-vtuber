"""Check the two painted lip surfaces in the actual exported, animated GLB.

A closed smile must collapse every row of the oral cavity onto a single arc.
Above the hand-off aperture, every column of the quiet line must collapse
instead. Also check the height and width of voiced and silent shapes.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motion"))
from bake import Glb
from face_accents import apply_face_accent
from glb_accessor import accessor
from retarget import bind


def lip_grids(model):
    grids = {}
    for track in bind(model.gltf):
        if track.path != "weights":
            continue
        node = model.gltf["nodes"][track.node]
        mesh = model.gltf["meshes"][node["mesh"]]
        names = mesh["extras"]["targetNames"]
        if "mouthOpen" not in names and "mouthRestHide" not in names:
            continue
        plate = "open" if "mouthOpen" in names else "rest"
        primitive, = mesh["primitives"]
        uv = accessor(model, primitive["attributes"]["TEXCOORD_0"])
        # Blender may reorder the exported vertices. Reconstruct the columns
        # of each drawing by U, each column ordered from top to bottom by V.
        columns, counts = np.unique(uv[:, 0], return_counts=True)
        if len(columns) < 30 or len(set(counts)) != 1 or min(counts) < 8:
            raise ValueError(f"{plate}: incomplete drawing grid")
        order = np.lexsort((uv[:, 1], uv[:, 0])).reshape(len(columns), -1)
        def positions(target):
            return 1000. * accessor(model, target["POSITION"])[order].astype(float)
        basis = positions(primitive["attributes"])
        shapes = np.array([positions(t) for t in primitive["targets"]])
        grids[plate] = track, basis, shapes
    if set(grids) != {"open", "rest"}:
        raise ValueError("Both lip drawings are required")
    return grids


def evaluate(grid, controls):
    track, basis, shapes = grid
    return basis + np.einsum("i,ijkl->jkl", track.sample(controls), shapes)


def check(path):
    grids = lip_grids(Glb(path))
    apertures = np.unique(np.r_[np.arange(0, 1.001, .01), .015, .045, .055, .089, .091])
    samples, gap = 0, 0.
    for pose in ("speech", "Surprised_A", "Surprised_B", "Angry_B", "Sad_A"):
        for form in (-1, -.7, 0, .7, 1):
            previous = -1.
            for opening in apertures:
                values = {"ParamMouthForm": form, "ParamMouthOpenY": opening}
                # After the initial gasp we can sweep the whole aperture
                # range, including the silent, rounded shape at contact.
                apply_face_accent(pose, 1.01, values)
                jaw = evaluate(grids["open"], values)
                line = evaluate(grids["rest"], values)
                for plate, hidden in ((line, opening >= .09), (jaw, opening == 0)):
                    if hidden:
                        gap = max(gap, float(np.max(np.ptp(plate, axis=1))))
                span = jaw[:, 0, 1] - jaw[:, -1, 1]
                height = span[len(span)//2]
                if not np.isfinite(jaw).all() or not np.isfinite(line).all():
                    raise ValueError(f"{pose}, {form}, {opening}: non-finite vertex")
                if height < previous - .005 or min(span) < -.005:
                    raise ValueError(f"{pose}, {form}, {opening}: inverted jaw {min(span)}, height {height}")
                previous = height
                if pose == "speech" and form == 0:
                    width = float(np.ptp(jaw[..., 0]))
                    if .24 <= opening <= .30 and not 16 < width < 18:
                        raise ValueError(f"Small vowel too narrow or too broad: {width:.3f} mm")
                    if opening == 1 and not (10.8 < height < 11.5 and 20 < width < 21):
                        raise ValueError(f"Wide vowel: {width:.3f} x {height:.3f} mm")
                samples += 1
    # 0.001 mm leaves room for 32-bit position and morph roundoff.
    if gap > .001:
        raise ValueError(f"Double lip stroke, collapsed grid spans {gap:.6f} mm")
    print(f"{samples} jaw poses, maximum residual span on hidden plate {gap:.6f} mm")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    check(parser.parse_args().glb)
