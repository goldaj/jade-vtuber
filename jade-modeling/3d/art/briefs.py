"""Sew an opaque, light mint brief between the two painted legs.

Use the r21 drawing grid. Every edge of the bias binding is part of the
surface, so the narrow ivory border follows the seam even at grazing angles.
"""
import math

import numpy as np

from body_finish import mix, rgb, smooth
from bodice_paint import draped_row
from fabric_seam import tailor_front


COUNT = 40
HALF = 30  # 30 outer edges per side plus ten on the shared gusset.
MIDDLE = 1890.5  # halfway between the original staggered leg centres


def strip(surface, top, bottom, side, *, closed=True):
    """Double the sampling across the curved panels, sharing every edge."""
    reverse = len(top) > len(bottom)
    if reverse:
        top, bottom = bottom, top
    step = 1 if len(top) == len(bottom) else 2
    edges = len(top) if closed else len(top) - 1
    if len(bottom) != edges * step + (0 if closed else 1):
        raise ValueError("Mismatched binding and leg openings")

    def sew(*vertices):
        surface.face(vertices[::-1] if reverse != (side == "R") else vertices, 1)

    for j in range(edges):
        k = (j + 1) % len(top)
        a, b, c, d = top[j], bottom[j*step], bottom[k*step], top[k]
        if step == 1:
            sew(a, b, c, d)
        else:
            mid = bottom[j*step+1]
            sew(a, b, mid)
            sew(a, mid, d)
            sew(d, mid, c)


def refine(points, closed):
    """Interleave cubic midpoints. Keep every original landmark."""
    p = np.pad(points, ((1, 2), (0, 0)), mode="wrap" if closed else "edge")
    mid = (-p[:-3] + 9*p[1:-2] + 9*p[2:-1] - p[3:]) / 16
    dense = np.stack((points, mid), axis=1).reshape(-1, points.shape[1])
    return dense if closed else dense[:-1]


def cotton(point, light=1, piping=0):
    """Continue one colour field around the piece, including the gusset."""
    x, _, depth = point
    outer = abs(x - MIDDLE) / 315
    shade = .86 + .056 * outer ** 2 + .024 * depth / 214
    shade += .038 * math.exp(-((outer - .55) / .31) ** 2)
    base = mix((177, 220, 202), (255, 249, 225), piping)
    return rgb(*(component * shade * light for component in base))


def hip_point(j, sign, t, offset, ease):
    """Drape from inside the dress to a low curved waistband."""
    angle = math.pi * j / HALF
    outer, facing = math.sin(angle), math.cos(angle)
    front, back = max(0, facing), min(0, facing)
    start = float(draped_row(1918, facing))
    edge = 2082 + 108 * front ** 2 + 36 * back ** 2
    end = 2106 + 134 * front ** 2 + 24 * front ** 6 + 198 * back ** 2
    if t is None:
        # Keep a panel for the flower. Additional rings carry the curve
        # of the cloth across the deeper back, well beyond the binding.
        panel = edge + 12 + min(38, .62 * (end - edge - 12))
        y = panel + offset * (end - panel)
    else:
        y = start + t * (edge - start) + offset
    ease -= 2.8 * math.exp(-((y - edge - 2) / 7.5) ** 2)
    u = (y - start) / (end - start)
    centre = 1920 + (MIDDLE - 1920) * smooth(y, 1935, 2240)
    width = 177 + (110 + 46 * facing ** 2) * u + ease
    x = centre + sign * width * outer
    base = 10 + 120 * facing
    depth = -14 + facing * ((190 if facing > 0 else 198) + 32 * outer ** 2)
    z = base + (depth - base) * u + facing * (9 * math.sin(math.pi * u) + ease)
    return x, y, z


def daisy(surface, top, bottom, unit, floor):
    """Inlay one small r21 daisy in the two front panels. Share all six
    boundary vertices so the pattern has no floating patch or depth offset.
    """
    corners = [top["L"][0], top["R"][1], bottom["R"][1],
               bottom["L"][0], bottom["L"][1], top["L"][1]]
    points = np.array([surface.points[i] for i in corners]) / unit
    points = np.column_stack((1920 + points[:, 0], floor - points[:, 2], -points[:, 1]))
    count = 40
    rings = [[] for _ in range(5)]
    for j in range(count):
        a = math.tau * j / count
        x, y = -math.sin(a), -math.cos(a)
        tip = 7.8 + 7.1 * (.5 + .5 * math.cos(5 * a)) ** .37
        left, right = (1, 2) if x < 0 else (5, 4)
        for ring, radius, pigment in zip(rings, (4.4, 5.3, tip, tip + 1.1, 17.0), (
            rgb(239, 177, 69), rgb(234, 221, 175), rgb(249, 246, 220), None, None
        )):
            # Interpolate within each half of the two sloping panels.
            u, v = abs(x) * radius / 33, .5 + y * radius / 38
            upper = (1-u) * points[0] + u * points[left]
            lower = (1-u) * points[3] + u * points[right]
            point = (1-v) * upper + v * lower
            ring.append(surface.vertex(*point, pigment or cotton(point), binding={"hips": 1.0}))

    def band(outside, inside, a, b):
        for j in range(a, b):
            surface.face((outside, inside[(j+1) % count], inside[j]), 1)

    surface.face(tuple(rings[0]), 1)
    for inner, outer in zip(rings, rings[1:]):
        strip(surface, outer, inner, "R")
    # The centre top and bottom are close to the rim. Split within
    # their tangents so neither fan folds back over a petal.
    sectors = (0, 7, 13, 20, 27, 33, count)
    for k, mid in enumerate((2, 10, 18, 22, 30, 38)):
        start, end = sectors[k:k+2]
        a, b = corners[k], corners[(k+1) % len(corners)]
        surface.face((a, b, rings[-1][mid]), 1)
        band(a, rings[-1], start, mid)
        band(b, rings[-1], mid, end)
    ids = [index for ring in rings for index in ring]
    surface.edit_groups.append(("Culotte · marguerite", ids))
    return ids


def waist(surface, unit, floor):
    """One front-to-back arc per side. Share the centre at both ends."""
    previous = {}
    belt, garment = [], []
    # The upper support is hidden inside the bodice at the waist. The
    # fabric begins only at the curved lower seam. Measurements in pixels.
    for t, offset, ease, light, piping in (
        (0, 0, 0, .56, None), (.38, 0, 0, .67, None),
        (.75, 0, 0, .77, None), (1, -8, 0, .79, None), (1, -2, 0, .56, None),
        (1, 0, 0, .75, .12), (1, 2, 1.6, .99, .98), (1, 7, 1.6, .98, .98),
        (1, 9, 1.2, .92, .18), (1, 12, 0, .96, 0), (None, 0, 0, 1, 0),
        (None, .20, 0, 1, 0), (None, .40, 0, 1, 0), (None, .60, 0, 1, 0),
        (None, .80, 0, 1, 0), (None, 1, 0, 1, 0),
    ):
        halves = {}
        for side, sign in (("L", 1), ("R", -1)):
            arc = []
            step = 2 if t is None and offset > 0 else 1
            for j in range(HALF * step + 1):
                if side == "R" and j in (0, HALF * step):
                    arc.append(halves["L"][j])
                    continue
                point = hip_point(j / step, sign, t, offset, ease)
                if piping is None:
                    pigment = rgb(199 * light, 138 * light, 121 * light)
                else:
                    pigment = cotton(point, light, piping)
                index = surface.vertex(*point, pigment, binding={"hips": 1.0})
                arc.append(index)
                if piping is not None:
                    garment.append(index)
                    if offset == 0 and t == 1:
                        belt.append(index)
            halves[side] = arc
            if previous:
                start = 1 if t is None and offset == 0 else 0
                strip(surface, previous[side][start:], arc[start:], side, closed=False)
        if t is None and offset == 0:
            garment.extend(daisy(surface, previous, halves, unit, floor))
        if not previous:
            surface.face(tuple(halves["L"] + halves["R"][-2:0:-1]), 1)
        previous = halves
    surface.edit_groups.append(("Culotte · taille", belt))
    return previous, garment


def gusset(surface, arc):
    """Continuous centre seam. Traverse the pattern from back to front."""
    bridge = []
    control = np.array([
        (2304, -212), (2356, -164), (2397, -137), (2423, -103), (2437, -64),
        (2441, -22), (2433, 34), (2412, 77), (2374, 121), (2316, 158), (2264, 176),
    ])
    for row, depth in refine(control, closed=False)[1:-1]:
        pigment = cotton((MIDDLE, row, depth))
        bridge.append(surface.vertex(MIDDLE, row, depth, pigment, binding={"hips": 1.0}))
    surface.edit_groups.append(("Culotte · gousset", [arc[-1], *bridge, arc[0]]))
    return bridge


def leg_curve(leg, sign, outer, front):
    """Shape the leg openings independently from the horizontal thigh ring."""
    x, _, z = leg.T
    row = 2320 - 154 * outer - 27 * outer ** 2 - 48 * front + 6 * np.maximum(outer, 0) ** 2
    offset = (1920 - MIDDLE) * np.clip((2350 - row) / 400, 0, 1)
    lateral = np.maximum(0, outer)
    return np.column_stack((x + offset - sign * 25 * lateral ** 2, row,
                            z - 3 - 10 * front * lateral ** 2))


# Cross sections of the cloth in the drawing grid. Sample the front and back
# independently at rows 2110..2410 (step 50), lateral 0..240 (step 48).
# The centre is mirrored with a horizontal tangent. Preserve the measured
# silhouette, the upper band and the round sections of the original legs.
FRONT = np.array([
    [164, 162, 157, 149, 133, 111],
    [176, 174, 169, 159, 146, 127],
    [187, 184, 178, 169, 165, 165],
    [194, 187, 176, 175, 182, 180],
    [182, 171, 157, 169, 184, 177],
    [149, 138, 137, 165, 181, 173],
    [ 94,  86, 131, 164, 179, 171],
], dtype=float)
BACK = np.array([
    [166, 165, 160, 153, 138, 113],
    [182, 182, 181, 176, 165, 144],
    [191, 198, 205, 206, 194, 180],
    [192, 207, 226, 231, 220, 202],
    [186, 206, 231, 243, 236, 215],
    [175, 191, 219, 238, 238, 218],
    [141, 160, 198, 225, 228, 205],
], dtype=float)


def sections(table, width, row):
    """Cubic interpolation in both directions. No central slope or ridge."""
    x = np.clip(width / 48, 0, table.shape[1] - 1)
    y = np.clip((row - 2110) / 50, 0, table.shape[0] - 1)
    i, j = x.astype(int), y.astype(int)
    padded = np.pad(table, ((1, 2), (1, 2)), mode="edge")
    padded[:, 0] = padded[:, 2]

    def curve(t, a, b, c, d):
        return b + .5 * t * (c - a + t * (2*a - 5*b + 4*c - d + t * (3*(b-c) + d-a)))

    rows = [curve(x-i, *(padded[j+v, i+u] for u in range(4))) for v in range(4)]
    return curve(y-j, *rows)


def fit_drape(surface, start, unit, floor):
    """Shape the connected garment and its supports with one smooth field."""
    points = np.asarray(surface.points[start:]) / unit
    x, y, z = points.T
    row, depth = floor - z, -y

    def ease(value, a, b):
        t = np.clip((value - a) / (b - a), 0, 1)
        return t * t * (3 - 2 * t)

    centre = (MIDDLE - 1920) * ease(row, 1935, 2240)
    width = np.abs(x - centre)
    side, facing = (x - centre) / 315, (depth + 14) / 205
    fall = ease(row, 2040, 2200) * (1 - ease(row, 2430, 2680))
    pressure = np.exp(-((row - (2180 + 74 * (1 - abs(side)))) / 19) ** 2)
    turn = ease(abs(side), .40, .82)
    x += fall * side * (9 * np.exp(-((row - 2270) / 150) ** 2) - 3.2 * turn * pressure)
    depth += fall * facing * (17 * np.exp(-((row - 2290) / 165) ** 2) - 4 * turn * pressure)
    support = np.where(facing > 0, sections(FRONT, width, row), -sections(BACK, width, row))
    fit = ease(row, 2115, 2220) * (1 - ease(row, 2375, 2428))
    fit *= (1 - ease(width, 174, 246)) * ease(abs(facing), .22, .45)
    depth += .96 * fit * (support - depth)
    # A shallow fold starts at each side of the elastic and dies away
    # across the panel. Keep its relief continuous at both side seams.
    path = row - (2260 - .52 * width + .00025 * width ** 2)
    tension = np.exp(-((width - 195) / 77) ** 2) * ease(width, 65, 138)
    roll = 2.4 * np.exp(-((path - 10) / 11) ** 2) - 2.9 * np.exp(-(path / 9) ** 2)
    depth += tension * roll * facing
    y[:] = -depth
    surface.points[start:] = [tuple(p) for p in points * unit]


def shade_cotton(surface, cloth, first_face):
    """Bake soft directional light into the unlit garment. Average over
    adjacent panels so the binding and embroidery retain the same light.
    """
    vertices = np.asarray(surface.points)
    normals = np.zeros_like(vertices)
    for indices in surface.faces[first_face:]:
        face = vertices[list(indices)]
        normal = np.cross(face[1] - face[-1], face[2] - face[0])
        normal /= max(1e-14, np.linalg.norm(normal))
        normals[list(indices)] += normal
    n = normals[cloth]
    n /= np.maximum(1e-14, np.linalg.norm(n, axis=1, keepdims=True))
    x, y, z = n.T
    key = np.clip(.35 * abs(y) + .65 * z - .42 * x, -.8, .8)
    light = .88 + .22 * key + .05 * abs(y) - .04 * x
    light += .042 * np.tanh((key - .11) * 6) + .03 * np.maximum(0, -x + .5 * z) ** 2
    for i, luminance in zip(cloth, light):
        surface.pigment[i] = tuple(np.clip(np.asarray(surface.pigment[i]) * luminance, 0, 1))


def sew_briefs(surface, openings, floor, unit):
    """Sew once on a double-density pattern and reuse the original leg UVs."""
    def pattern(indices):
        x, y, z = np.asarray([surface.points[i] for i in indices]).T / unit
        return np.column_stack((1920 + x, floor - z, -y))

    base, first_face = len(surface.points), len(surface.faces)
    halves, garment = waist(surface, unit, floor)
    bridge = gusset(surface, halves["L"])
    garment.extend(bridge)
    for side, sign in (("L", 1), ("R", -1)):
        bone = "upperLeg." + side
        rim = halves[side] + bridge
        leg = openings[side]
        if len(leg) != COUNT:
            raise ValueError("Each thigh must match the 40-edge leg pattern")
        # From the inner diagonal on the front around the outer leg to the
        # inner diagonal on the back. The remaining sector meets the gusset.
        thigh = [leg[(k - 5) % COUNT] for k in range(COUNT)]
        angle = math.tau * (np.arange(len(rim)) / 2 - 5) / COUNT
        outer, front = np.sin(angle), np.cos(angle)
        radial = np.column_stack((sign * outer, np.zeros_like(outer), front))
        top, lower = pattern(rim), refine(pattern(thigh), closed=True)
        seam = leg_curve(lower, sign, outer, front)
        # A quarter turn across the fork keeps a smooth horizontal tangent
        # along the shared seam. Measure binding width on the pattern, not Y.
        turn = np.clip((-outer - .15) / .60, 0, 1)
        turn = turn ** 2 * (3 - 2 * turn)
        span = np.linalg.norm(seam - top, axis=1)
        previous = rim
        start = len(surface.points)
        for t, rise, ease, light, piping in (
            (.14, 0, .16, 1, 0), (.28, 0, .35, 1, 0), (.43, 0, .46, 1, 0),
            (.58, 0, .52, 1, 0), (.73, 0, .50, 1, 0), (.87, 0, .5, 1, 0),
            (1, 13, .50, .99, 0), (1, 10, .45, .95, 0), (1, 8, .83, 1, .98),
            (1, 3, .92, .99, .98), (1, 1, .56, .89, .78), (1, 0, 0, .68, 0),
        ):
            ring = []
            progress = t * (1 - 14 / span) if t < 1 else 1 - rise / span
            across = progress + turn * (np.sin(math.pi * progress / 2) - progress)
            along = progress + turn * (1 - np.cos(math.pi * progress / 2) - progress)
            depth = progress + turn * (progress ** 2 * (3 - 2 * progress) - progress)
            positions = top + (seam - top) * np.column_stack((across, along, depth))
            pinch = 1.35 * math.exp(-((rise - 1) / 7) ** 2) if t == 1 else 0
            positions += (ease - pinch) * radial * (1 - turn[:, None])
            for k, point in enumerate(positions):
                pigment = cotton(point, light, piping)
                weight = smooth(progress[k], 0, 1)
                ring.append(surface.vertex(*point, pigment, binding={"hips": 1 - weight, bone: weight}))
            strip(surface, previous, ring, side)
            previous = ring
        garment.extend(range(start, len(surface.points)))
        surface.edit_groups.append(("Culotte · bord." + side, previous))

        # Carry the very same seam vertices and weights into the original
        # thigh. The first millimetres are in the shadow of the binding.
        for distance, shade in ((2, .53), (9, .78), (26, .94), (74, 1), (156, 1)):
            ring = []
            progress = distance / (lower[:, 1] - seam[:, 1])
            reach = 1 - (1 - progress) ** 3
            points = seam + (lower - seam) * np.column_stack((reach, progress, reach))
            points -= 1.35 * math.exp(-((distance + 1) / 7) ** 2) * radial * (1 - turn[:, None])
            for k, point in enumerate(points):
                skin = surface.pigment[thigh[k // 2]]
                pigment = tuple(c * shade for c in skin)
                ring.append(surface.vertex(*point, pigment, binding={bone: 1.0}))
            strip(surface, previous, ring, side)
            previous = ring
        strip(surface, previous, thigh, side)
    fit_drape(surface, base, unit, floor)
    shade_cotton(surface, garment, first_face)
    garment = tailor_front(surface, garment, first_face, floor, unit, MIDDLE)
    surface.edit_groups.append(("Culotte", garment))
