"""Profile finish on Jade's skinned garment, arms and shoes.

Coordinates use the native drawing grid. Corrections enter around the side
and posterior quadrants, leaving the frontal texture mapping in place.
"""
import math

import numpy as np


ARM_PAINT_END = 2972


def smooth(value, start, end):
    t = min(1.0, max(0.0, (value - start) / (end - start)))
    return t * t * (3 - 2 * t)


def surface_point(part, x, row, angle, radius, middle, depth_at):
    cosine = math.cos(angle)
    side = smooth(math.acos(cosine), math.radians(33), math.radians(77))
    depth = depth_at(part, x, row, angle, radius, middle)
    if not side:
        return x, row, depth
    if part.startswith("upperArm"):
        hand = smooth(row, 2510, 2845)
        hand_row = row + (ARM_PAINT_END - 2845) * hand * side
        hand_depth = depth + side * (depth_at(part, x, hand_row, angle, radius, middle) - depth)
        # Keep the tip outside the fabric as the fingers track its side.
        direction = 1 if part.endswith(".L") else -1
        x += direction * side * (8 * smooth(row, 2260, 2530) + 15 * hand)
        return x, hand_row, hand_depth
    if part == "skirt":
        hem = smooth(row, 2710, 2940)
        pleat = (1 - math.cos(11 * angle + .2)) * .5
        row -= 16 * hem * side * pleat
        depth += 7 * math.sin(angle)**2 * cosine * hem * side * (1 - 2 * pleat)
    if part.startswith("upperLeg"):
        calf = math.exp(-((row - 3860) / 315)**2)
        depth -= 13 * max(0, -cosine) * calf * side
        cuff = math.exp(-((row - 4351) / 11)**4)
        x += (x - middle) * .075 * cuff * side
        depth += 2.5 * cosine * cuff * side
        low = smooth(row, 4650, 4730)
        arch = math.exp(-((depth - 27) / 42)**2)
        counter = smooth(-depth, 5, 48)
        row -= (32 * arch + 28 * counter) * low * side
    return x, row, depth


def cap_skin(part, row):
    if part.startswith("upperArm") and row > 2710:
        return (235 / 255, 181 / 255, 164 / 255)
    return None


def fill_arm_underpaint(front):
    # The frontal layers end before some of the new side contours. Their
    # transparent pixel RGB is black and must not mix into the fingers.
    coverage = np.clip((front[:, 3:4] - 25) / 170, 0, 1)
    warm_skin = np.array([249, 207, 188], dtype=float)
    return coverage * front[:, :3] + (1 - coverage) * warm_skin


def footwear_pigment(part, row, cosine):
    if not part.startswith("upperLeg") or cosine >= .77:
        return None
    if 4338 <= row <= 4369:
        edge = min(1.0, abs(row - 4352) / 14)
        return tuple(v / 255 for v in (143 - 30 * edge, 187 - 32 * edge, 162 - 32 * edge))
    if row < 4705 - 8 * max(0, -cosine):
        return None
    blend = smooth(row, 4697, 4730)
    return tuple(value / 255 for value in (93 - 32 * blend, 118 - 31 * blend, 103 - 29 * blend))


def make_heel(part, sections, surface_class, rig, materials):
    """Shape the rear block as a small tapered solid skinned to the foot."""
    if not part.startswith("upperLeg"):
        return
    floor, left, right, *_ = sections[-1]
    center = (left + right) * .5
    heel = surface_class(part)
    rings = [
        (floor - 49, 42, 33),
        (floor - 40, 46, 37),
        (floor - 5, 40, 32),
        (floor, 34, 27),
    ]
    count = 24
    for row, width, length in rings:
        for i in range(count):
            angle = math.tau * i / count
            sheen = 1 + .10 * math.sin(angle)
            pigment = tuple(v * sheen / 255 for v in (65, 89, 80))
            heel.vertex(center + width * math.sin(angle), row,
                        -53 + length * math.cos(angle), pigment)
    for r in range(len(rings) - 1):
        for i in range(count):
            n = (i + 1) % count
            heel.face((r * count + i, (r + 1) * count + i,
                       (r + 1) * count + n, r * count + n), 1)
    heel.face(tuple(range(count)), 1)
    heel.face(tuple(reversed(range((len(rings)-1) * count, len(rings) * count))), 1)
    obj = heel.mesh(rig, materials)
    obj.name = "Talon " + part.rsplit(".", 1)[1]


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
