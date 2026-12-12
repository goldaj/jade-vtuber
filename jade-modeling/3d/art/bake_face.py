"""Wrap the native frontal ink and side-study skin on the sculpted head."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from bake_paint import HEAD, IRIS_IDS, MODEL, PACKAGE
from facial_volume import (ATLAS_HEIGHT, ATLAS_WIDTH, BOTTOM, GUTTER, HEAD_HEIGHT,
                           NECK, NECK_HEIGHT, TOP, cross_section)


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
             and not any(term in d.name for term in (*IRIS_IDS, "MOUTH_NEUTRAL_CLEAN"))]
    crop = np.array((1630., 545., 2210., 1045.))
    scale = 1.4
    native = np.asarray(render(draws, textures, crop, scale, isolate=names)[0], dtype=float)
    phi = np.linspace(0, 2*np.pi, ATLAS_WIDTH)
    facing = np.degrees(np.arccos(np.clip(np.cos(phi), -1, 1)))
    output = np.empty((ATLAS_HEIGHT, ATLAS_WIDTH, 3), dtype=np.uint8)
    for i, row in enumerate(np.linspace(TOP, BOTTOM, HEAD_HEIGHT)):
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
        hairline = 1-smooth(613,645,row)
        color = color*(1-hairline)+np.array([68,97,64])*hairline
        output[i] = np.rint(np.clip(color,0,255)).astype(np.uint8)
    # Continue skin around the sternomastoid. The native clavicle strokes
    # are frontal markings and would otherwise repeat on the rear surface.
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
        output[HEAD_HEIGHT+GUTTER+i] = np.rint(color).astype(np.uint8)
    output[HEAD_HEIGHT:HEAD_HEIGHT+GUTTER//2] = output[HEAD_HEIGHT-1]
    output[HEAD_HEIGHT+GUTTER//2:HEAD_HEIGHT+GUTTER] = output[HEAD_HEIGHT+GUTTER]
    Image.fromarray(output).save(HERE/"face-skin.png", optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", type=Path, required=True)
    parser.add_argument("--core", type=Path, required=True)
    args = parser.parse_args()
    bake(args.tools, args.core)
