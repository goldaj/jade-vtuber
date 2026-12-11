"""Bake the neutral mobile Cubism paint into a compact orthographic texture atlas.

Requires the owner's local Cubism Core and Jade's existing offline rasterizer.
Only the resulting atlas and contours are needed for the Blender build.
"""

import argparse
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
MODELING = HERE.parents[1]
PACKAGE = MODELING / "assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45"
MODEL = PACKAGE / "Jade_r21_mobile.model3.json"
ART_SCALE = 0.65
ATLAS_SIZE = 2048

# Bounds in the original Cubism drawing canvas. Closed eye overlays include
# the underlying cheek/skin at the top and bottom of the eyelid travel.
HEAD = ["RESTORED_FACE", "MOUTH_SOCKET", "MOUTH_NEUTRAL", "EYE_L_", "EYE_R_"]
IRIS_IDS = ["EYE_L_SOCKET_SKIN", "EYE_R_SOCKET_SKIN"]
PARTS = [
    ("hairBack", ["RESTORED_HAIR_BACK"], None),
    ("ear.L", ["RESTORED_EAR_L"], None),
    ("ear.R", ["RESTORED_EAR_R"], None),
    ("head", HEAD, (1630, 545, 2210, 1045)),
    ("neck", ["RESTORED_NECK"], None),
    ("torso", ["RESTORED_TORSO"], None),
    ("skirt", ["RESTORED_SKIRT"], None),
    ("upperArm.L", ["ARM_R_WHOLE"], None),  # Old Cubism arm IDs are screen-side.
    ("upperArm.R", ["ARM_L_WHOLE"], None),
    ("upperLeg.L", ["LEG_FOOT_L_CONTINUOUS"], None),
    ("upperLeg.R", ["LEG_FOOT_R_CONTINUOUS"], None),
    ("hair.L", ["RESTORED_HAIR_LOCK_L"], None),
    ("hair.R", ["RESTORED_HAIR_LOCK_R"], None),
    ("fringe", ["RESTORED_HAIR_CAP"], None),
    ("brow.L", ["BROW_L_MASTER"], None),
    ("brow.R", ["BROW_R_MASTER"], None),
    ("lid.L", HEAD, (1976, 689, 2155, 832)),
    ("lid.R", HEAD, (1689, 689, 1862, 832)),
    ("mouth", ["MOUTH_OPEN_"], (1849, 888, 1989, 977)),
]


def bake_motion_art(model, default, textures, render):
    """Keep the original eye and mouth paint available as independent surfaces."""
    images = Image.new("RGBA", (512, 512))
    data = {"images": {}, "hair": {}}
    for row, (side, x, y, right, bottom) in enumerate(
        (("R", 1686, 683, 1867, 834), ("L", 1972, 683, 2158, 834))
    ):
        crop = (x, y, right, bottom)
        mask_id = f"EYE_{side}_APERTURE_MASK"
        iris_id = f"EYE_{side}_SOCKET_SKIN"
        mask_drawables = [replace(draw, opacity=1) if draw.name.endswith(mask_id) else draw for draw in default]
        mask, _ = render(mask_drawables, textures, np.array(crop), 1.0, isolate=[mask_id])
        iris, _ = render(default, textures, np.array(crop), 1.0, isolate=[iris_id], clipping=False)
        offset = (4, 4 + row * 164)
        images.paste(iris, offset)
        # Horizontal and vertical clips use the same painted aperture.
        open_pixels = np.asarray(mask)[:, :, 3] >= 128
        yy = np.nonzero(open_pixels)[0]
        data["images"][f"iris.{side}"] = {
            "crop": crop, "atlas": offset,
            "aperture": [[int(y + j), int(x + np.flatnonzero(line)[0]), int(x + np.flatnonzero(line)[-1])]
                         for j, line in enumerate(open_pixels) if line.any()],
            "apertureY": [int(y + yy.min()), int(y + yy.max())],
        }
        lash_id = f"EYE_{side}_LID_FRAME"
        # This second plate covers the unaltered eye with native skin when the
        # refusal lid descends. Its lower limit follows the lowered lash.
        lower = model.drawables({f"ParamJadeRefusalLid{side}": 1})[0]
        frame, _ = render(lower, textures, np.array(crop), 1.0, isolate=[lash_id])
        skin, _ = render(default, textures, np.array(crop), 1.0, isolate=["RESTORED_FACE"])
        frame_alpha = np.array(frame.getchannel("A"))
        for column in range(frame_alpha.shape[1]):
            indices = np.flatnonzero(frame_alpha[:, column] > 170)
            if not len(indices):
                frame_alpha[:, column] = 0
                continue
            first = indices[0]
            frame_alpha[max(0, first - 49):first, column] = 255
        skin.putalpha(Image.fromarray(frame_alpha))
        skin.alpha_composite(frame)
        offset = (208, 4 + row * 164)
        images.paste(skin, offset)
        data["images"][f"refusal.{side}"] = {"crop": crop, "atlas": offset}

    neutral_mouth = (1849, 888, 1989, 977)
    mouth, _ = render(default, textures, np.array(neutral_mouth), 1.0, isolate=["MOUTH_NEUTRAL_CLEAN"])
    images.paste(mouth, (4, 332))
    data["images"]["lips"] = {"crop": neutral_mouth, "atlas": (4, 332)}
    draw_index = next(i for i, draw in enumerate(default) if draw.name.endswith("MOUTH_OPEN_INTERIOR"))
    opened = model.drawables({"ParamMouthOpenY": 1})[0][draw_index]
    data["mouth"] = {
        "positions": np.around(opened.positions, 3).tolist(),
        "triangles": opened.triangles.reshape(-1, 3).tolist(),
        **{name: np.around(model.drawables({"ParamMouthOpenY": 1, "ParamMouthForm": form})[0][draw_index].positions
                          - opened.positions, 3).tolist()
           for name, form in (("Positive", 1), ("Negative", -1))}
    }
    for control, drawable_id in (
        ("hairCenterLeft", "RESTORED_HAIR_CAP"), ("hairCenterRight", "RESTORED_HAIR_CAP"),
        ("hairAhoge", "RESTORED_HAIR_CAP"), ("hairBackTips", "RESTORED_HAIR_BACK")
    ):
        channel = "ParamJadeHair" + {
            "hairCenterLeft": "BangCenterL", "hairCenterRight": "BangCenterR",
            "hairAhoge": "Ahoge", "hairBackTips": "BackTips",
        }[control]
        index = next(i for i, draw in enumerate(default) if draw.name.endswith(drawable_id))
        source = default[index]
        data["hair"][control] = {
            "positions": np.around(source.positions, 3).tolist(), "triangles": source.triangles.reshape(-1, 3).tolist(),
            **{name: np.around(model.drawables({channel: value})[0][index].positions - source.positions, 3).tolist()
               for name, value in (("Positive", 1), ("Negative", -1))}
        }
    images.save(HERE / "motion-paint.png", optimize=True)
    (HERE / "motion-art.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n",
                                         encoding="utf-8")


def make_atlas():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--tools", type=Path, required=True, help="directory containing render_jade_art_review.py")
    args.add_argument("--core", type=Path, required=True)
    opt = args.parse_args()
    sys.path.insert(0, str(opt.tools))
    from render_jade_art_review import CoreModel, render

    refs = json.loads(MODEL.read_text(encoding="utf-8-sig"))["FileReferences"]
    textures = [np.asarray(Image.open(PACKAGE / p).convert("RGBA")) for p in refs["Textures"]]
    model = CoreModel(PACKAGE / refs["Moc"], opt.core)
    default = model.drawables({})[0]
    blink = model.drawables({"ParamEyeLOpen": 0, "ParamEyeROpen": 0})[0]
    talk = model.drawables({"ParamMouthOpenY": 1})[0]
    records = {}
    pictures = {}
    for name, ids, bounds in PARTS:
        draws = blink if name.startswith("lid.") else talk if name == "mouth" else default
        if bounds is None:
            pos = np.concatenate([d.positions for d in draws if d.opacity > 0 and any(q in d.name for q in ids)])
            bounds = [*np.floor(pos.min(axis=0) - 2), *np.ceil(pos.max(axis=0) + 2)]
        crop = np.array(bounds, dtype=float)
        isolate = ids
        if name == "head":
            isolate = [d.name for d in default if any(term in d.name for term in HEAD)
                       and not any(term in d.name for term in (*IRIS_IDS, "MOUTH_NEUTRAL_CLEAN"))]
        im, _ = render(draws, textures, crop, ART_SCALE, isolate=isolate)
        if name.startswith("lid."):
            # Keep only the skin/ink needed to replace the native neutral
            # drawing, including a small matching skin margin. A rectangular
            # cheek decal leaves a seam at half blink and half aperture.
            original,_ = render(default,textures,crop,ART_SCALE,isolate=HEAD)
            delta=np.max(np.abs(np.asarray(im,dtype=int)[:,:,:3]-
                                np.asarray(original,dtype=int)[:,:,:3]),axis=2)
            mask=Image.fromarray(((delta>4)*255).astype(np.uint8))
            mask=mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.0))
            im.putalpha(Image.fromarray(np.minimum(np.asarray(im.getchannel("A")),np.asarray(mask))))
        if name == "torso":
            # The shirt artist airbrushed its neckline over the neck drawing.
            # Bake that gradient before the 3D alpha test so it stays smooth
            # across the two independently weighted surfaces.
            under,_ = render(default,textures,crop,ART_SCALE,isolate=["RESTORED_NECK"])
            neck = np.asarray(under,dtype=float)
            shirt = np.array(im)
            coverage = shirt[:,:,3].astype(float)/255
            at_neck = (neck[:,:,3]>225) & (coverage>0) & (coverage<1)
            ramp = np.clip((coverage-.38)/.62,0,1)[at_neck,None]
            shirt[at_neck,:3] = np.rint(neck[at_neck,:3]*(1-ramp)+shirt[at_neck,:3]*ramp)
            im = Image.fromarray(shirt)
        rgba = np.asarray(im)
        alpha = rgba[:, :, 3] >= 100
        sections = []
        valid_rows = np.flatnonzero(alpha.any(axis=1))
        if not len(valid_rows):
            raise ValueError(f"No native paint for {name}")
        rows = list(range(valid_rows[0], valid_rows[-1] + 1, 5))
        if rows[-1] != valid_rows[-1]:
            rows.append(valid_rows[-1])
        for row in rows:
            pixels = np.flatnonzero(alpha[row])
            if len(pixels):
                sections.append([round(crop[1] + (row + .5) / ART_SCALE, 2),
                                 round(crop[0] + pixels[0] / ART_SCALE, 2),
                                 round(crop[0] + (pixels[-1] + 1) / ART_SCALE, 2),
                                 *np.median(rgba[row, pixels, :3], axis=0).astype(int).tolist()])
        records[name] = {"crop": list(map(int, crop)), "sections": sections}
        pictures[name] = im
    # Choose the lowest available skyline for each rectangle, preserving
    # a four-texel guard band on each edge.
    atlas = Image.new("RGBA", (ATLAS_SIZE, ATLAS_SIZE))
    skyline = np.zeros(ATLAS_SIZE, dtype=int)
    for name in sorted(pictures, key=lambda n: -pictures[n].height):
        im = pictures[name]
        width = im.width + 8
        heights = np.lib.stride_tricks.sliding_window_view(skyline, width).max(axis=1)
        x = int(np.argmin(heights))
        y = int(heights[x])
        if y + im.height + 8 > ATLAS_SIZE:
            raise ValueError(f"{name} exceeds atlas at {y + im.height}")
        # Duplicate edge texels into the gutter to keep mip levels from
        # sampling transparent black on compressed facial shapes.
        padded=np.pad(np.asarray(im),((4,4),(4,4),(0,0)),mode="edge")
        atlas.paste(Image.fromarray(padded),(x,y))
        records[name]["atlas"] = [x + 4, y + 4, im.width, im.height]
        skyline[x:x + width] = y + im.height + 8
    dest = HERE / "paint.png"
    atlas.save(dest, optimize=True)
    sources = [MODEL, PACKAGE / refs["Moc"], *(PACKAGE / p for p in refs["Textures"])]
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    data = {"source": {p.relative_to(PACKAGE).as_posix(): sha(p) for p in sources},
            "atlasSHA256": sha(dest), "artScale": ART_SCALE, "atlasSize": ATLAS_SIZE, "parts": records}
    (HERE / "profiles.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n",
                                        encoding="utf-8")
    bake_motion_art(model, default, textures, render)


if __name__ == "__main__":
    make_atlas()
