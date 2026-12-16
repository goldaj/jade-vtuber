"""Loose ends of Jade's painted central fringe, registered to the r21 atlas."""

import math

import numpy as np

from hair_landmarks import spline


# Guides in texels of the cropped fringe, from the buried root to the tip.
# Each station is (paint X, paint Y, half-width). The final vector offsets
# the tip in X/Y (texels) and depth (native drawing units).
# fmt: off
LOCKS = (
    ("Left", (-1, 0, -9), [
        (178, 282, 10), (174, 309, 14), (176, 341, 15), (181, 370, 9),
        (188, 395, 5.2), (192, 408, 4), (194, 413, .7)]),
    ("Left", (0, -5, 2), [
        (190, 279, 13), (193, 310, 16), (198, 343, 15), (203, 370, 10),
        (212, 396, 7), (218, 407, 4.3), (222, 411, .7)]),
    # A shorter offshoot emerges from under the broad lock near its bevel.
    ("Left", (1, -2, 0), [
        (201, 311, 8), (209, 343, 12), (216, 369, 10), (224, 386, 8),
        (231, 399, 7), (237, 410, 4.5), (243, 414, .7)]),
    ("Left", (1, 0, 9), [
        (205, 269, 17), (219, 307, 36), (235, 340, 49), (247, 366, 46),
        (253, 380, 37), (254, 392, 32), (264, 405, 20), (273, 413, 10), (281, 415, 1.1)]),
    ("Right", (-3, 1, -7), [
        (281, 274, 18), (284, 307, 21), (296, 337, 17), (304, 365, 13),
        (301, 395, 7), (297, 412, 4), (292, 419, .6)]),
    ("Right", (2, -6, 3), [
        (313, 275, 14), (318, 311, 18), (323, 341, 17), (321, 366, 11),
        (316, 393, 7), (309, 412, .5)]),
    ("Right", (1, -7, -13), [
        (339, 286, 9), (339, 321, 11), (338, 348, 9), (337, 371, 5.5),
        (333, 392, 4), (327, 405, .45)]),
    # This painted S-shaped wisp crosses the broad middle lock and the
    # right-hand fan. Its free end turns forward across their surfaces.
    ("Left", (4, 1, 23), [
        (232, 267, 7), (236, 298, 11), (244, 321, 11), (259, 342, 9),
        (279, 360, 7), (301, 372, 5), (317, 378, .5)]),
)
# fmt: on


# Chart each end on its own strip. In the 2D layer these locks overlap
# and several tips touch skin or borrow colours from the next stroke.
# The eight islands fit in the unused corner of the original front atlas.
CELL_W, CELL_H, PAD = 132, 264, 5
W, H = CELL_W - 2*PAD, CELL_H - 2*PAD


def chart(index):
    return 544 + CELL_W*(index%4) + PAD, 908 + CELL_H*(index//4) + PAD


def paint_tips(atlas, color):
    from hair_projection import sample

    t = np.linspace(0, 1, H)[:,None]
    s = np.linspace(-1, 1, W)[None,:]

    def step(a, b, x):
        u = np.clip((x-a)/(b-a), 0, 1)
        return u*u*(3-2*u)

    for i, (_, _, stations) in enumerate(LOCKS):
        guide = np.asarray(stations)
        path = np.array([spline(guide, v) for v in t[:,0]])
        center, row, radius = path.T[:,:,None]
        rgb = sample(color,center+s*radius,row)*255
        # The strand over the ear is lit on the outer side. Across the
        # central parting a small hooked stroke catches the opposite light.
        sign = (-1,-1,1,-1,1,1,-1,-1)[i]
        direction = s*sign
        offset = .07*np.sin(6*t+1.4*i)
        fade = step(.23, .79, t)
        dark = np.array([53,87,48])
        core = np.array([116,148,65])
        ridge = np.exp(-((direction-.36-offset)/.48)**2)
        hue = core + (np.array([158,180,76])-core)*(.56*ridge[...,None])
        center_tint = (.20 if i in (3,7) else .46) * fade
        rgb += (hue-rgb)*center_tint[...,None]

        def stroke(x, half, ink, strength):
            amount = step(half+.074, half-.016, abs(direction-x)) * strength
            rgb[:] += (np.asarray(ink)-rgb)*amount[...,None]

        # A dark under-edge and a thinner, broken return in yellow-green.
        # Taper their widths with the physical size of the ring.
        rim = np.clip(1.38 / np.maximum(radius,3.8),.044,.27)
        stroke(-1, rim, dark, .87*step(.18,.62,t))
        stroke(1, .49*rim, [61,99,51], .72*fade)
        stroke(.83-rim+offset, .024+.30*rim, [249,238,156],
               .64*step(.17,.61,t)*step(1,.70,t))
        stroke(-.76+rim-.7*offset, .03+.19*rim, [154,181,99],
               .52*step(.27,.60,t)*step(1,.83,t))
        if i in (3,7):
            stroke(.40+.23*np.sin(3*t),.046,[222,218,122],
                   .41*step(.22,.57,t)*step(1,.85,t))
        x,y = chart(i)
        atlas[y-PAD:y+H+PAD,x-PAD:x+W+PAD,:3] = np.pad(
            np.clip(rgb/255,0,1), ((PAD,PAD),(PAD,PAD),(0,0)),mode="edge")


def trim_backing(alpha):
    """Keep the original root sheet under the overlaps and between the temples."""
    y, x = np.ogrid[: alpha.shape[0], : alpha.shape[1]]
    left = np.interp(y, [310, 330, 359, 375], [169, 164, 168, 170])
    right = np.interp(y, [310, 330, 359, 375], [343, 348, 348, 347])
    ends = np.interp(
        x,
        [160, 174, 189, 207, 231, 256, 281, 300, 318, 337, 352],
        [365, 355, 349, 362, 363, 350, 342, 357, 351, 358, 365],
    )
    # A signed distance avoids tiny floating triangles on the return just
    # above the moving tips where the sculpt meets the original stroke.
    margin = np.maximum(np.maximum(left-x, x-right),ends-y)
    np.minimum(alpha, .45+margin/8, out=alpha)


def add_tips(surface, rgba, crop, scale, support):
    """Sweep thin closed sections, with native front paint and pigmented backs."""
    from front_paint import WIDTH, HEIGHT

    groups = {"Left": [], "Right": []}
    count = 12
    for mark, (side, (tip_x, tip_y, tip_depth), stations) in enumerate(LOCKS):
        tile_x, tile_y = chart(mark)
        coords = {}
        rows = []
        guide = np.asarray(stations)
        for t in np.linspace(0, 1, 27):
            u, v, half = spline(guide, t)
            half = max(0.35, half)
            ease = t * t * (3 - 2 * t)
            thickness = min(7.0, half * 0.40)
            # Embed the root under the original front paint. The exposed
            # edge thins with the width of the drawing towards the tip.
            lift = -12 * (1 - ease) ** 2 + tip_depth * ease
            ring = []
            for j in range(count):
                angle = math.tau * j / count
                across, normal = math.sin(angle), math.cos(angle)
                sample_x = u + half * across
                x = crop[0] + (sample_x + 0.5 + tip_x * ease) / scale
                # Follow the drawn bottom edge at the native head height. The
                # painted UVs stay on the original lock as its end is lowered.
                drop = 8 if tip_depth in (-9,23) else 12
                y = crop[1] + (v + 0.5 + (tip_y + drop) * ease) / scale
                d = support(x, y) + lift + thickness * (normal - 1)
                # The reverse inherits pigment from just inside this painted
                # lock. Sampling the edge itself would copy transparent skin.
                ix, iy = round(u + 0.80 * half * across), round(v)
                tint = rgba[iy, ix, :3]
                if rgba[iy, ix, 3] < 0.80:
                    painted = np.flatnonzero(rgba[iy, :, 3] > 0.85)
                    tint = rgba[iy, painted[np.argmin(abs(painted - ix))], :3]
                index = surface.vertex(
                    x, y, d, tuple(tint * (0.81 + 0.12 * abs(across)))
                )
                coords[index] = ((tile_x+.5+(across+1)*.5*(W-1))/WIDTH,
                                 1-(tile_y+.5+t*(H-1))/HEIGHT)
                ring.append(index)
            groups[side].append((float(t), ring))
            rows.append(ring)
        for a, b in zip(rows, rows[1:]):
            for j in range(count):
                k = (j + 1) % count
                front = math.cos(math.tau * (j + 0.5) / count) >= 0
                face = (a[j], b[j], b[k], a[k])
                surface.face(face, 0 if front else 1, [coords[i] for i in face] if front else None)
        surface.face(rows[0][::-1], 1)
        surface.face(rows[-1], 1)
        surface.edit_groups.append((f"Tip {len(surface.edit_groups)+1:02d} {side}",
                                    [v for ring in rows for v in ring]))
    return groups
