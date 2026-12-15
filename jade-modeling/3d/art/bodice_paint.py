"""Bake the r21 bodice and its two sleeves onto a continuous cloth material."""

import math
from pathlib import Path

import bpy
import numpy as np


# Match the front's 0.65 texels per drawing unit and leave four texels of
# padding around each island to avoid colour bleed in the phone's mipmaps.
SIZE = (1280, 800)
FRONT = (4, 4, 1272, 528)
CUFFS = {-1: (4, 540, 632, 256), 1: (644, 540, 632, 256)}


def blend(a, b, weight):
    return a + (b - a) * weight[..., None]


def ease(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def sample(image, x, y):
    """Bilinear texels from a Blender image seen in top-down drawing space."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    a = blend(image[j, i], image[j, i + 1], x - i)
    b = blend(image[j + 1, i], image[j + 1, i + 1], x - i)
    return blend(a, b, y - j)


def panel_colors(panel, project, reverse, ring):
    _, _, w, h = FRONT
    theta = np.linspace(-math.pi, math.pi, w, dtype=np.float32)
    side, facing = np.sin(theta), np.cos(theta)
    rows, centers, widths = np.asarray(panel, dtype=np.float32).T[:3]
    y = np.linspace(rows[0], rows[-1], h, dtype=np.float32)[:, None]
    x = np.interp(y, rows, centers) + side * np.interp(y, rows, widths)
    # Fill the panel hidden by the arm in the original paintings. Soften
    # the fold below the armpit and carry the belt seam round the side.
    crease = np.exp(-(((y - 1560) / 180) ** 2) - (facing / 0.55) ** 2)
    gather = np.cos(14 * theta + 0.003 * y) * np.exp(-(((y - 1840) / 65) ** 2))
    shade = 0.98 - 0.14 * crease + 0.032 * gather
    base = np.array([166, 198, 177], dtype=np.float32) / 255 * shade[..., None]
    front, alpha = project(x, y)
    # The collar fades to transparent skin in the Live2D stack. Fill that
    # small exposed area from the neck, rather than bleeding green across it.
    collar = (abs(x - 1920) < 175) & (y < 1210) & (facing > 0)
    base[collar] = np.array([252, 235, 221]) / 255
    opacity = np.where(collar, ease(alpha, 0, 0.28), ease(alpha, 0.84, 0.99))
    colors = blend(base, front, ease(facing, 0.06, 0.48) * opacity)
    # Use the painted back only between the sleeves. The top part of the
    # back study is hidden behind hair, and the outer columns contain skin.
    ax, ay, width, height, start, end = ring
    longitude = np.mod(theta / math.tau, 1)
    rear = sample(reverse, ax + longitude * (width - 1), ay + (y - start) / (end - start) * (height - 1))
    back = ease(-facing, 0.50, 0.78) * ease(y, 1540, 1660)
    # Continue the skirt's side paint through the join. Keep the flower
    # on the front and let the existing curved belt supply the only seam.
    waist = (1 - ease(facing, 0.39, 0.82)) * ease(y, 1800, 1932)
    return blend(colors, rear, np.maximum(back, waist))


def printed_leaf(colors, angle, t):
    """Unwrap the full leaf from the side study across the outer sleeve."""
    ref = bpy.data.images.load(str(Path(__file__).with_name("jade-profil-dos.png")), check_existing=False)
    try:
        width, height = ref.size
        pixels = np.empty((height, width, 4), dtype=np.float32)
        ref.pixels.foreach_get(pixels.ravel())
        # Source rectangle 373..422 x 352..382 excludes the hair and hem.
        x = 396 + 29 * (angle - 1.11)
        y = 365 + 118 * (t - 0.705)
        ink = sample(pixels[::-1, :, :3], x, y)
        mask = ease(x, 373, 376) * (1 - ease(x, 420, 422))
        mask = mask * ease(y, 352, 357) * (1 - ease(y, 378, 382))
        return blend(colors, ink, mask * (1 - ease(ink[..., 0], 0.42, 0.65)))
    finally:
        bpy.data.images.remove(ref)


def sleeve_colors(sign, sections, project, contour):
    _, _, w, h = CUFFS[sign]
    angle = sign * np.linspace(-math.pi, math.pi, w, dtype=np.float32)
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    row = np.interp(t, np.linspace(0, 1, len(sections)), np.asarray(sections)[:, 0])
    # Keep the creases from the front painting, but replace its truncated
    # print with the complete leaf on the outer face of the sleeve.
    y = row - (57 + 36 * np.sin(angle)) * t**4
    outer = np.interp(y, contour[:, 0], contour[:, 2 if sign > 0 else 1])
    seam = np.interp(y, [1189, 1220, 1300, 1400, 1450, 1510, 1610], [344, 370, 346, 312, 300, 301, 292])
    fraction = 0.08 + 0.87 * (0.5 + 0.5 * np.sin(np.clip(0.89 * angle - 0.24, -1.57, 1.57)))
    inner = 1924 + sign * seam
    x = inner + (outer - inner) * fraction
    front, alpha = project(x, y)
    fold = 0.046 * np.cos(5 * angle + t) + 0.024 * np.cos(9 * angle - 0.3 * t)
    shade = 0.98 + 0.045 * np.sin(angle) + fold * t
    base = np.array([165, 196, 176], dtype=np.float32) / 255 * shade[..., None]
    weight = ease(angle, -1.6, -0.7) * (1 - ease(angle, 1.77, 2.26))
    weight = weight * ease(alpha, 0.84, 0.99) * ease(t, 0.05, 0.28)
    if sign > 0:
        weight *= 1 - ease(t, 0.48, 0.65) * ease(angle, -0.07, 0.24)
    colors = blend(base, front, weight)
    if sign > 0:
        colors = printed_leaf(colors, angle, t)
    # Cuff stitching follows the tilted rim, not the flat outline in the atlas.
    stitch = np.exp(-(((t - 0.91) / 0.005) ** 2))
    return colors * (1 - 0.32 * stitch - 0.18 * ease(t, 0.98, 1))[..., None]


def cloth_material(turn_material, pixels, data, turnaround, reverse, panel, sections):
    torso = data["parts"]["torso"]
    ax, ay = torso["atlas"][:2]
    ox, oy = torso["crop"][:2]

    def project(x, y):
        x = ax + (x - ox) * data["artScale"] - 0.5
        y = ay + (y - oy) * data["artScale"] - 0.5
        texel = sample(pixels[::-1], x, y)
        return texel[..., :3], texel[..., 3]

    material = turn_material.copy()
    material.name = "Jade | corsage et manches"
    node = next(n for n in material.node_tree.nodes if n.type == "TEX_IMAGE")
    atlas = np.ones((SIZE[1], SIZE[0], 4), dtype=np.float32)

    def store(island, colors):
        x, y, w, h = island
        atlas[y - 4 : y + h + 4, x - 4 : x + w + 4, :3] = np.pad(
            colors, ((4, 4), (4, 4), (0, 0)), mode="edge"
        )

    store(FRONT, panel_colors(panel, project, reverse[::-1, :, :3], turnaround["rings"]["torso"]))
    for sign, island in CUFFS.items():
        store(island, sleeve_colors(sign, sections, project, np.asarray(torso["sections"])))
    image = bpy.data.images.new("Jade bodice", width=SIZE[0], height=SIZE[1], alpha=False)
    image.pixels.foreach_set(atlas[::-1].ravel())
    image.pack()
    node.image = image
    return material
