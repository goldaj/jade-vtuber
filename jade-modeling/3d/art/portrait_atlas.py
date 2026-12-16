"""Drawing coordinates shared by the AR portrait baker and Blender rig."""
from pathlib import Path
import math

import numpy as np


HERE = Path(__file__).parent
ATLAS_WIDTH = 2048
HEAD_HEIGHT = 848
# Match the neck's circumference to its vertical density. Stretching this
# strip over the 2048 px atlas made the jaw shadow bleed into the shoulders.
NECK_WIDTH = 416
NECK_HEIGHT = 168
GUTTER = 8
BROW_OFFSET = 11
INSET = HEAD_HEIGHT + GUTTER + NECK_HEIGHT
ATLAS_HEIGHT = INSET + 320

# Concentrate samples on the lower half of the head and the anterior arc.
# The hair covers the crown and the occiput. Keep both seam texels identical.
FOREHEAD = 626.
FOREHEAD_V = 114.
FOCUS = .62


def head_row(row, top, bottom):
    return float(np.interp(row, [top, FOREHEAD, bottom], [0, FOREHEAD_V, HEAD_HEIGHT - 1]))


def head_rows(top, bottom):
    return np.interp(np.arange(HEAD_HEIGHT), [0, FOREHEAD_V, HEAD_HEIGHT - 1],
                     [top, FOREHEAD, bottom])


def arc_u(longitude):
    return longitude + FOCUS * math.sin(math.tau * longitude) / math.tau


def arc_angles():
    arc = np.linspace(0, math.tau, ATLAS_WIDTH)
    angle = arc.copy()
    # Invert the strictly increasing longitude map at texel centres.
    for _ in range(6):
        angle -= (angle + FOCUS * np.sin(angle) - arc) / (1 + FOCUS * np.cos(angle))
    return angle


# One alpha-tested strip for all facial actions, in native drawing coordinates.
# Each slot is the top left of an inset, then texels per drawing unit.
SLOTS = {
    "iris.R": (4, 6, 2.), "iris.L": (374, 6, 2.),
    "lid.R": (754, 6, 1.4), "lid.L": (1005, 6, 1.4),
    "mouth": (1264, 6, 2.), "lips": (1552, 6, 2.),
    "brow.R": (1264, 196, 1.5), "brow.L": (1500, 196, 1.5),
    "closed.R": (1844, 4, 1.), "closed.L": (1844, 163, 1.),
}


def detail_uv(name, crop, x, row):
    u, v, scale = SLOTS[name]
    return ((u + (x - crop[0]) * scale) / ATLAS_WIDTH,
            1 - (INSET + v + (row - crop[1]) * scale) / ATLAS_HEIGHT)


def portrait_image():
    import bpy
    image = bpy.data.images.load(str(HERE / "face-skin.png"), check_existing=True)
    if not image.packed_file:
        image.pack()
    return image


def detail_materials(materials):
    import bpy
    name = "Jade | iris, paupières et lèvres"
    material = bpy.data.materials.get(name)
    if material is None:
        material = materials[0].copy()
        material.name = name
        next(n for n in material.node_tree.nodes if n.type == "TEX_IMAGE").image = portrait_image()
    return (material, *materials[1:])
