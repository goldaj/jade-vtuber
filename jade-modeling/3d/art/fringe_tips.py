"""Loose ends of Jade's painted central fringe, registered to the r21 atlas."""

import math

import numpy as np

from hair_landmarks import spline


# Guides in texels of the cropped fringe, from the buried root to the tip.
# Each station is (paint X, paint Y, half-width). The final vector offsets
# the tip in X/Y (texels) and depth (native drawing units).
# fmt: off
LOCKS = (
    ("Left", (4, -2, -9), [
        (178, 282, 10), (174, 309, 14), (176, 341, 15), (181, 370, 9),
        (188, 395, 5), (193, 412, .5)]),
    ("Left", (3, -8, 2), [
        (190, 279, 13), (193, 310, 16), (198, 343, 15), (203, 370, 10),
        (212, 396, 7), (221, 411, .6)]),
    # A shorter offshoot emerges from under the broad lock near its bevel.
    ("Left", (1, -2, 0), [
        (201, 311, 8), (209, 343, 12), (216, 369, 10), (224, 386, 8),
        (231, 400, 6), (238, 410, 3.8), (243, 414, .5)]),
    ("Left", (1, 0, 9), [
        (205, 269, 17), (219, 307, 36), (235, 340, 49), (247, 366, 46),
        (253, 380, 37), (254, 392, 32), (267, 405, 17), (276, 414, 7), (281, 416, .7)]),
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
    alpha[(x >= left) & (x <= right) & (y >= ends)] = 0


def add_tips(surface, rgba, crop, scale, support, paint_uv):
    """Sweep thin closed sections, with native front paint and pigmented backs."""
    groups = {"Left": [], "Right": []}
    count = 12
    for side, (tip_x, tip_y, tip_depth), stations in LOCKS:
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
                y = crop[1] + (v + 0.5 + tip_y * ease) / scale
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
                paint_x = crop[0] + (sample_x + 0.5) / scale
                paint_y = crop[1] + (v + 0.5) / scale
                surface.uv[index] = paint_uv("fringe", paint_x, paint_y)
                ring.append(index)
            groups[side].append((float(t), ring))
            rows.append(ring)
        for a, b in zip(rows, rows[1:]):
            for j in range(count):
                k = (j + 1) % count
                front = math.cos(math.tau * (j + 0.5) / count) >= 0
                surface.face((a[j], b[j], b[k], a[k]), 0 if front else 1)
        surface.face(rows[0][::-1], 1)
        surface.face(rows[-1], 1)
    return groups
