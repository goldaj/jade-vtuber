"""Wrap the native frontal ink and side-study skin on the sculpted head."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageFilter

from bake_paint import HEAD, IRIS_IDS, MODEL, PACKAGE
from facial_volume import BOTTOM, NECK, TOP, cross_section
from portrait_atlas import (ATLAS_HEIGHT, ATLAS_WIDTH, HEAD_HEIGHT, NECK_HEIGHT, GUTTER,
                            BROW_OFFSET, INSET, SLOTS, NECK_WIDTH, arc_angles, head_rows)
import portrait_ink


HERE = Path(__file__).parent


def smooth(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def bake(tools, core):
    sys.path.insert(0, str(tools))
    from render_jade_art_review import CoreModel, render
    files = json.loads(MODEL.read_bytes())["FileReferences"]
    model = CoreModel(PACKAGE/files["Moc"], core)
    draws = model.drawables({})[0]
    textures = [np.asarray(Image.open(PACKAGE/p).convert("RGBA")) for p in files["Textures"]]
    names = [d.name for d in draws if any(term in d.name for term in HEAD)
             and not any(term in d.name for term in (*IRIS_IDS, "MOUTH_NEUTRAL_CLEAN", "LID_FRAME"))]
    crop = np.array((1630., 545., 2210., 1045.))
    scale = 2.
    native = np.asarray(render(draws, textures, crop, scale, isolate=names)[0], dtype=float)
    portrait_ink.socket_ground(native, crop, scale)
    phi = arc_angles()
    facing = np.degrees(np.arccos(np.clip(np.cos(phi), -1, 1)))
    output = np.empty((INSET, ATLAS_WIDTH, 3), dtype=np.uint8)
    for i, row in enumerate(head_rows(TOP, BOTTOM)):
        mid, radius, *_ = cross_section(float(row))
        x = mid+radius*np.sin(phi)
        # Sample premultiplied pigments so transparent edge texels do not
        # introduce dark lashes or a sawtooth along the mandibular contour.
        px = np.clip((x-crop[0])*scale-.5, 0, native.shape[1]-1)
        py = np.clip((row-crop[1])*scale-.5, 0, native.shape[0]-1)
        ix, iy = px.astype(int), int(py)
        rgba = np.zeros((ATLAS_WIDTH,4))
        for dx in (0, 1):
            for dy in (0, 1):
                samples = native[min(iy+dy, native.shape[0]-1), np.minimum(ix+dx,native.shape[1]-1)]
                factor = np.abs(1-dx-(px-ix)) * abs(1-dy-(py-iy)) * samples[:,3]/255
                rgba[:,:3] += samples[:,:3]*factor[:,None]
                rgba[:,3] += factor
        ink = rgba[:,:3]/np.maximum(.00001,rgba[:,3:])
        # Pigment on the cheek, jaw and underside in the profile painting.
        # No line from the frontal 2D silhouette runs over the turning cheek.
        shade = smooth(45, 122, facing)*(.38+.45*smooth(857,1018,row))
        base = np.array([254,232,215])*(1-shade[:,None])+np.array([231,179,156])*shade[:,None]
        cheek = smooth(835,900,row)
        exposure = 1-smooth(88-33*cheek, 90-14*cheek, facing)
        alpha = (exposure*rgba[:,3])[:,None]
        color = base*(1-alpha)+ink*alpha
        # The crown is underneath the hair and uses its dark root colour.
        hairline = 1-smooth(571,609,row)
        # Exposed forehead continues warmly beneath the separated bangs.
        # The clipped source only starts at row 627, below the roots.
        warmth = smooth(564,607,row)*(1-smooth(607,660,row))*(1-smooth(56,83,facing))
        color = color*(1-warmth[:,None])+np.array([246,181,158])*warmth[:,None]
        color = color*(1-hairline)+np.array([68,97,64])*hairline
        output[i] = np.rint(np.clip(color,0,255)).astype(np.uint8)
    # Continue skin around the sternomastoid. The native clavicle strokes
    # are frontal markings and would otherwise repeat on the rear surface.
    phi = np.linspace(0, 2*np.pi, NECK_WIDTH)
    facing = np.degrees(np.arccos(np.clip(np.cos(phi), -1, 1)))
    neck_crop = np.array((np.min(NECK[:,1])-4, NECK[0,0]-4, np.max(NECK[:,2])+4, NECK[-1,0]+4))
    neck = np.asarray(render(draws, textures, neck_crop, 1., isolate=["RESTORED_NECK"])[0])
    for i,row in enumerate(np.linspace(NECK[0,0],NECK[-1,0],NECK_HEIGHT)):
        left, right = (np.interp(row,NECK[:,0],NECK[:,k]) for k in (1,2))
        x = (left+right)/2 + .5*(right-left)*np.sin(phi)
        samples = neck[round(row-neck_crop[1]),np.rint(x-neck_crop[0]).astype(int)]
        under_chin = 1-smooth(1000,1170,row)
        side = np.array([249,216,195])*(1-under_chin)+np.array([226,170,151])*under_chin
        alpha = (1-smooth(40,84,facing))*samples[:,3]/255
        color = samples[:,:3]*alpha[:,None]+side*(1-alpha[:,None])
        # A warm, short angular shadow is visible directly beneath the jaw
        # on the approved front portrait. Let the diffuse skin take over at
        # the sternomastoid. Nothing is projected around the back of the neck.
        jaw = 1049 - .49*np.hypot(x-1921, 5)
        turn = 1-smooth(28,92,facing)
        shade = (1-smooth(jaw-2, jaw+3.5, row)) * turn
        pigment = np.array([202,133,117]) + 6*smooth(1003,1049,row)
        color += (pigment-color)*(.67*shade)[:,None]
        # Taper the reflected light to a thin stroke as the neck turns.
        rim = (1-smooth(2,7,np.abs(facing-62))) * smooth(1014,1050,row) * (1-smooth(1106,1165,row))
        color += (np.array([252,182,155])-color)*(.45*rim)[:,None]
        output[HEAD_HEIGHT+GUTTER+i] = np.pad(
            np.rint(color).astype(np.uint8), ((GUTTER,ATLAS_WIDTH-NECK_WIDTH-GUTTER),(0,0)), mode="edge"
        )
    output[HEAD_HEIGHT:HEAD_HEIGHT+GUTTER//2] = output[HEAD_HEIGHT-1]
    output[HEAD_HEIGHT+GUTTER//2:HEAD_HEIGHT+GUTTER] = output[HEAD_HEIGHT+GUTTER]
    atlas = Image.new("RGBA", (ATLAS_WIDTH, ATLAS_HEIGHT))
    atlas.paste(Image.fromarray(output), (0, 0))
    bake_actions(atlas, model, textures, render)
    atlas.save(HERE/"face-skin.png", optimize=True)


def bake_actions(atlas, model, textures, render):
    """Keep skin, iris, moving lids, brow and lip ink on one mobile texture."""
    parts = json.loads((HERE / "profiles.json").read_bytes())["parts"]
    motion = json.loads((HERE / "motion-art.json").read_bytes())["images"]
    draws = model.drawables({})[0]
    shut = model.drawables({"ParamEyeLOpen": 0, "ParamEyeROpen": 0})[0]
    talk = model.drawables({"ParamMouthOpenY": 1})[0]
    for name, (u, v, scale) in SLOTS.items():
        part = name.replace("closed.", "lid.")
        crop = np.array((motion[part] if part in motion else parts[part])["crop"])
        if name.startswith("iris."):
            part = f"EYE_{name[-1]}_SOCKET_SKIN"
            paint, _ = render(draws, textures, crop, scale, isolate=[part], clipping=False)
            paint = portrait_ink.iris(paint, name[-1], crop, scale)
        elif name.startswith("closed."):
            part = f"EYE_{name[-1]}_CLOSED_TRUE"
            paint, _ = render(shut, textures, crop, scale, isolate=[part])
            paint = portrait_ink.closed_lash(paint, scale)
        elif name.startswith("lid."):
            prefix = f"EYE_{name[-1]}_"
            paint, _ = render(draws, textures, crop, scale, isolate=["RESTORED_FACE"])
            white, _ = render(draws, textures, crop, scale, isolate=[prefix+"OPEN_MASTER"])
            frame, _ = render(draws, textures, crop, scale, isolate=[prefix+"LID_FRAME"])
            # Cut an aperture in the skin. A separate upper and lower arc
            # then meet along the real closed eye without scaling the iris.
            # Tiny pinholes in the painted sclera otherwise take bites out
            # of the iris where the two alpha-tested surfaces overlap.
            aperture = white.getchannel("A").filter(ImageFilter.MaxFilter(9))
            aperture = aperture.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(.7))
            outside = 255 - np.asarray(aperture)
            paint.putalpha(Image.fromarray(np.minimum(np.asarray(paint.getchannel("A")), outside)))
            paint = portrait_ink.liner(paint, frame, white, crop, scale)
        else:
            ink = {"mouth": "MOUTH_OPEN_", "lips": "MOUTH_NEUTRAL_CLEAN",
                   "brow.L": "BROW_L_MASTER", "brow.R": "BROW_R_MASTER"}[name]
            paint, _ = render(talk if name == "mouth" else draws, textures, crop, scale, isolate=[ink])
            if name.startswith("brow."):
                aligned = crop + np.array([0, BROW_OFFSET, 0, BROW_OFFSET])
                fringe, _ = render(draws, textures, aligned, scale, isolate=["RESTORED_HAIR_CAP"])
                paint = portrait_ink.brow(paint, fringe, scale)
            if name == "lips":
                skin, _ = render(draws, textures, crop, scale, isolate=["RESTORED_FACE", "MOUTH_SOCKET"])
                paint = portrait_ink.resting_lip(paint, skin, crop, scale)
            if name == "mouth":
                paint = portrait_ink.open_lip(paint, crop, scale)
        # A minified mobile sample may touch the neighbour outside the UV
        # island. Extend the guard texels to avoid a rectangular dark seam.
        guarded = np.pad(np.asarray(paint), ((3, 3), (3, 3), (0, 0)), mode="edge")
        atlas.paste(Image.fromarray(guarded), (u-3, INSET + v-3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", type=Path, required=True)
    parser.add_argument("--core", type=Path, required=True)
    args = parser.parse_args()
    bake(args.tools, args.core)
