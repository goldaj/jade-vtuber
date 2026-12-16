"""Fit the blouse and sleeve openings to the front painting and depth study.

The r21 drawing contains both sleeves on the torso layer. Its outer contour
therefore describes the cuffs, not a cross section through the ribcage.
"""

import math

import numpy as np

from body_finish import smooth
from bodice_paint import CUFFS, FRONT, SIZE, cloth_material, draped_row, panel_v, sleeve_tuck, folded_sleeve
from hair_landmarks import spline
from motion_rig import shape_key


# Native drawing row, centre X, half-width, front and back depths. The upper
# width follows the painted underarm seams. The last ring tucks into the skirt.
PANEL = np.array(
    [
        (1143, 1924, 150, 40, -185),
        (1154, 1924, 223, 50, -195),
        (1170, 1924, 294, 58, -201),
        (1190, 1924, 345, 71, -206),
        (1218, 1924, 375, 90, -215),
        (1250, 1924, 363, 110, -227),
        (1310, 1924, 341, 144, -245),
        (1380, 1925, 318, 178, -254),
        (1440, 1926, 305, 205, -255),
        (1510, 1926, 303, 233, -249),
        (1560, 1926, 299, 246, -243),
        (1610, 1926, 293, 243, -237),
        (1660, 1926, 284, 232, -224),
        (1720, 1924, 271, 219, -204),
        (1780, 1923, 260, 214, -192),
        (1826, 1921, 257, 210, -186),
        (1852, 1920, 259, 208, -183),
        (1870, 1920, 252, 205, -180),
        (1890, 1920, 240, 200, -176),
        (1926, 1920, 240, 197, -174),
        (1940, 1920, 239, 195, -173),
        (1950, 1920, 219, 174, -155),
    ]
)

# A slanted ring closes around each arm. The fabric turns inside the opening
# at the rim so the underside also has a painted hem.
# Row, lateral offset, width radius, depth centre and radius, cuff slope.
SLEEVE = np.array(
    [
        (1189, 304, 21, -77, 20, 0),
        (1203, 320, 49, -77, 55, 0),
        (1242, 327, 76, -81, 87, 0),
        (1290, 334, 93, -89, 107, 3),
        (1357, 344, 102, -100, 120, 10),
        (1430, 359, 110, -114, 132, 25),
        (1490, 371, 116, -130, 138, 40),
        (1540, 380, 119, -142, 144, 50),
        (1568, 385, 120, -147, 147, 55),
    ]
)


# The unwrap places its seams behind the body. U grows in the same direction
# as the rings. Use separate islands for the two sleeves to keep the printed
# leaf on the correct arm.
COUNT = 48


def connect(cloth, upper, lower, island, top, bottom):
    x, y, w, h = island
    v0 = 1 - (y + 0.5 + top * (h - 1)) / SIZE[1]
    v1 = 1 - (y + 0.5 + bottom * (h - 1)) / SIZE[1]
    for j in range(COUNT):
        k = (j + 1) % COUNT
        u0 = (x + 0.5 + j * (w - 1) / COUNT) / SIZE[0]
        u1 = (x + 0.5 + (j + 1) * (w - 1) / COUNT) / SIZE[0]
        cloth.face((upper[j], lower[j], lower[k], upper[k]), 0, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)])


def build_bodice(surface_class, rig, materials, pixels, data):
    cloth = surface_class("torso")
    abdomen, ribs, shoulders = [], [], []

    def vertex(x, row, depth, pigment, belly, chest, shoulder):
        i = cloth.vertex(x, row, depth, pigment)
        abdomen.append(belly)
        ribs.append(chest)
        shoulders.append(shoulder)
        return i

    panel = [spline(PANEL, t) for t in np.linspace(0, 1, 50)]
    sections = [spline(SLEEVE, t) for t in np.linspace(0, 1, 22)]
    angles = np.linspace(-math.pi, math.pi, COUNT, endpoint=False)
    previous, last_v = [], 0
    for row, center, width, front, back in panel:
        ring = []
        v = panel_v(row)
        free = smooth(row, 1250, 1400) * (1 - smooth(row, 1770, 1860))
        low = free * math.exp(-(((row - 1730) / 110) ** 2))
        high = free * math.exp(-(((row - 1510) / 175) ** 2))
        for angle in angles:
            side, facing = math.sin(angle), math.cos(angle)
            x = center + side * width
            depth = (front + back) / 2 + (front - back) / 2 * facing
            # Slight fullness at the side of the chest, fading into the belt.
            depth += 47 * facing * side**2 * math.exp(-(((row - 1515) / 210) ** 2))
            # Offsets are millimetres in Blender's X, -depth, up axes.
            # Keep the collar and waistband at their own attachment points.
            belly = (1.0 * side * low, -3.8 * max(0, facing) * low, 0.5 * low)
            forward = 5.7 if facing > 0 else 1.5
            chest = (2.6 * side * high, -forward * facing * high, (3.2 + 1.2 * facing) * high)
            cap = smooth(abs(side), 0.45, 1) * math.exp(-(((row - 1280) / 158) ** 2))
            shoulder = (0.8 * side * cap, 0.65 * cap, 1.9 * cap)
            y = float(draped_row(row, facing)) if row > 1860 else row
            ring.append(vertex(x, y, depth, (0.56, 0.68, 0.59), belly, chest, shoulder))
        if previous:
            connect(cloth, previous, ring, FRONT, last_v, v)
        else:
            cloth.face(tuple(ring), 1)
        previous, last_v = ring, v
    cloth.face(tuple(reversed(previous)), 1)

    for sign, island in CUFFS.items():
        previous, last_v = [], 0
        for i, (row, lateral, width, mid, depth_radius, slope) in enumerate(sections):
            ring = []
            t = i / (len(sections) - 1)
            for angle in angles:
                side, facing = math.sin(angle), math.cos(angle)
                outer = side * sign
                y = row - slope * outer - 10 * t * facing**2
                tuck = 4.5 * sleeve_tuck(sign * angle, t) + folded_sleeve(sign * angle, t)
                x = 1924 + sign * lateral + side * (width - tuck)
                fold = 4 * math.sin(5 * angle + 0.8 * t) * t
                depth = mid + (depth_radius + fold - tuck) * facing
                shoulder = (sign * 0.85, 0.55, 1.95 - 0.6 * t)
                ring.append(vertex(x, y, depth, (0.60, 0.74, 0.65), (0, 0, 0), (0, 0, 0), shoulder))
            if previous:
                connect(cloth, previous, ring, island, last_v, t)
            else:
                cloth.face(tuple(ring), 1)
            previous, last_v = ring, t
        # Roll the cuff in and back up the arm. Reflected light decreases
        # inside the sleeve, down to the little occluded cap above the arm.
        for inset, lift, pigment in (
            (6, 1, (0.56, 0.69, 0.59)),
            (12, 12, (0.43, 0.58, 0.49)),
            (18, 38, (0.32, 0.48, 0.41)),
            (26, 91, (0.25, 0.37, 0.31)),
        ):
            inside = []
            for angle in angles:
                side, facing = math.sin(angle), math.cos(angle)
                fold = 4 * math.sin(5 * angle + 0.8)
                x = 1924 + sign * (385 - 0.13 * lift) + (120 - inset) * side
                y = 1568 - 55 * side * sign - 10 * facing**2 - lift
                depth = -147 + (147 + fold - inset) * facing + 0.24 * lift
                light = 1 + 0.07 * facing + 0.075 * side * sign + 0.012 * fold
                tint = tuple(c * light for c in pigment)
                inside.append(vertex(x, y, depth, tint, (0, 0, 0), (0, 0, 0), (sign * 0.85, 0.55, 1.35)))
            for j in range(COUNT):
                k = (j + 1) % COUNT
                cloth.face((ring[j], inside[j], inside[k], ring[k]), 1)
            ring = inside
        cloth.face(tuple(reversed(ring)), 1)

    material = cloth_material(materials[2], pixels, data, panel, sections)
    mesh = cloth.mesh(rig, (material, materials[1]))
    points = np.asarray(cloth.points)
    for name, offsets in (
        ("breathAbdomen", abdomen),
        ("breathRibs", ribs),
        ("breathShoulders", shoulders),
    ):
        shape_key(mesh, name, points + np.asarray(offsets) * 0.001)
    return mesh
