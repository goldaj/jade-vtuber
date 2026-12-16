"""Profile finish on Jade's skinned garment, arms and shoes.

Coordinates use the native drawing grid. Corrections enter around the side
and posterior quadrants, leaving the frontal texture mapping in place.
"""

import numpy as np


ARM_PAINT_END = 2972


def smooth(value, start, end):
    t = min(1.0, max(0.0, (value - start) / (end - start)))
    return t * t * (3 - 2 * t)


def rgb(r, g, b):
    return tuple(min(255, max(0, v))/255 for v in (r,g,b))


def mix(a, b, weight):
    return tuple(x + weight * (y - x) for x,y in zip(a,b))


def skin(outer, front):
    shade = .5 - .45*outer - .19*front
    return rgb(255 - 13*shade, 233 - 38*shade, 217 - 38*shade)


def fill_arm_underpaint(front):
    # The frontal layers end before some of the new side contours. Their
    # transparent pixel RGB is black and must not mix into the fingers.
    coverage = np.clip((front[:, 3:4] - 25) / 170, 0, 1)
    warm_skin = np.array([249, 207, 188], dtype=float)
    return coverage * front[:, :3] + (1 - coverage) * warm_skin


def clean_reference_strip(kind, view, row, x0, strip, valid, skin, arm_section):
    """Keep skin linework on its proper arm and take the arm out of cloth."""
    red, green, blue, alpha = strip.T
    if kind == "arm" and view == "side" and row >= 615:
        return (alpha > 170) & (red >= green * 1.035) & (red >= blue * 1.07) & (skin | (red > 112))
    if kind == "skirt" and view == "side" and 363 <= row <= 730:
        left, right, _, _ = arm_section("arm", min(row, 718))
        x = x0 + np.arange(len(strip))
        in_arm = (x >= left - 5) & (x <= right + 5)
        warm = (red >= green * .965) & (red > blue + 5)
        return valid & ~(in_arm & warm)
    return valid
