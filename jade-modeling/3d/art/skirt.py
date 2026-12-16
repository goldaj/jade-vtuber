"""Jade's flared skirt. Model the scalloped lower edge as a hem, not a row.

The drawing has only a few opaque pixels at the bottom of the last petal.
Wrapping that horizontal span around the body would pull the entire skirt
into one point. Here the flared panels reach a full ring and turn under it.
"""

import math

import numpy as np

from bodice_paint import (
    band_colors,
    blend,
    draped_row,
    ease,
    join_seam,
    motif_coverage,
    painted_material,
    sample,
    stamp,
)


# Native row, centre, half-width, front and rear limits. Follow r21 up to
# the last full section. The profile includes the added 14.5 mm on either
# side of the lower third measured against the side drawing.
RINGS = np.array(
    [
        (1908, 1920, 216, 171, -150),
        (1934, 1920, 233, 186, -163),
        (1940, 1920, 239, 192, -169),
        (1946, 1919, 242, 193, -170),
        (1962, 1918, 253, 194, -171),
        (1985, 1918, 268, 195, -178),
        (2020, 1917, 286, 201, -191),
        (2070, 1915, 314, 219, -213),
        (2140, 1912, 354, 252, -249),
        (2220, 1910, 399, 293, -293),
        (2300, 1907, 442, 331, -336),
        (2380, 1906, 481, 366, -376),
        (2460, 1904, 516, 394, -410),
        (2540, 1903, 551, 420, -439),
        (2620, 1902, 586, 445, -466),
        (2700, 1902, 618, 471, -495),
        (2770, 1899, 642, 488, -514),
        (2820, 1896, 660, 500, -527),
        (2860, 1895, 665, 509, -538),
        (2900, 1895, 668, 518, -546),
        (2930, 1895, 670, 524, -551),
        (2946, 1895, 671, 526, -552),
        (2956, 1895, 671, 527, -553),
        (2960, 1895, 670, 526, -552),
    ],
    dtype=np.float32,
)

# Each tuck starts below a specific point on the waistband and opens into
# a softer, wider channel at the hem. Angles are measured from centre front.
# Waist angle, lower angle, width, relative depth, row at which the fold sets.
PLEATS = (
    (-3.05, -3.07, 0.059, 0.55, 1950),
    (-2.82, -2.71, 0.084, 0.96, 1940),
    (-2.42, -2.30, 0.080, 0.60, 2110),
    (-2.05, -2.11, 0.098, 1.01, 1940),
    (-1.71, -1.84, 0.068, 0.72, 1950),
    (-1.27, -1.33, 0.103, 0.84, 1940),
    (-0.94, -0.77, 0.095, 0.72, 2030),
    (-0.60, -0.51, 0.053, 0.53, 2230),
    (-0.45, -0.36, 0.078, 1.00, 1940),
    (-0.13, -0.21, 0.071, 0.48, 2140),
    (0.20, 0.27, 0.070, 0.93, 1940),
    (0.76, 0.94, 0.090, 1.08, 1940),
    (1.07, 1.23, 0.067, 0.67, 2070),
    (1.40, 1.37, 0.086, 0.73, 1940),
    (1.95, 1.89, 0.118, 0.94, 1940),
    (2.18, 2.27, 0.081, 0.52, 2200),
    (2.78, 2.75, 0.094, 1.08, 1940),
)

SCALLOPS = 36
SAMPLES = 12
COUNT = SCALLOPS * SAMPLES
SIZE = (2048, 768)


def folds(theta, row):
    """Sculpt and paint from the same fold trajectories around the body."""
    shape = (len(row), len(theta))
    groove, rim, ink = [np.zeros(shape, dtype=np.float32) for _ in range(3)]
    fall = ease(row, 1940, 2960)
    arc_progress = 0.4 * fall + 0.6 * np.sqrt(fall)
    for start, end, width, strength, anchor in PLEATS:
        # Process only the relevant patch, including any wrap at centre back.
        delta = (theta - start + math.pi) % math.tau - math.pi
        columns = abs(delta) < abs(end - start) + 4 * width
        arc = delta[columns] - (end - start) * arc_progress
        arc += math.sin(7 * end) * 0.029 * np.sin(math.pi * fall)
        u = arc / (width * (0.66 + 0.34 * fall))
        depth = strength * ease(row, anchor - 12, anchor + 95)
        groove[:, columns] += depth * np.exp(-(u**2))
        rim[:, columns] += depth * np.exp(-((u - 1.45) ** 2))
        # The dark edge of the painted fold widens towards the hem.
        edge = 0.12 + 0.5 * ease(row, anchor + 5, 2830)
        edge += 0.15 * np.sin(row * 0.01 + 5 * end)
        ink[:, columns] += depth * ease(u, -0.48, -0.34) * (1 - ease(u, edge - 0.12, edge))
    return groove, rim, ink


def scallop_phase():
    # Sample more densely at the rounded tips of the elliptical arcs.
    phase = (np.arange(COUNT) % SAMPLES) / SAMPLES
    return 0.13 * phase + 0.435 * (1 - np.cos(math.pi * phase))


def hem_drop(theta, facing):
    # Twelve samples per scallop at the brim. The two sides close a little higher than the
    # middle, as on the master drawing. The edge remains round in profile.
    phase = scallop_phase()
    scallop = np.sqrt(1 - (2 * phase - 1) ** 2)
    return (
        -50
        + 46 * facing**2
        + 12 * facing
        + (26 + 3 * np.sin(5 * theta)) * scallop
        + 5 * np.sin(3 * theta + 0.7)
    )


def shape_rings(theta):
    row, middle, width, front, back = (column[:, None] for column in RINGS.T)
    side, facing = np.sin(theta), np.cos(theta)
    groove, rim, _ink = folds(theta, row)
    fall = ease(row, 1942, 2960)
    radius = 1 + (0.022 + 0.067 * fall) * (0.14 * rim - groove)
    # Keep the measured depth, and the hand clearance along the lateral seam.
    radius -= np.maximum(radius - 1, 0) * ease(np.maximum(abs(side), abs(facing)), 0.945, 0.995)
    x = middle + side * width * radius
    depth = (front + back) / 2 + (front - back) / 2 * facing * radius
    y = draped_row(row, facing) + ease(row, 2620, 2960) * (hem_drop(theta, facing) - 6 * groove)
    return x, y, depth


def print_fabric(colors, source, theta, row, scale, crop):
    """Lay the r21 motif out once per panel, in continuous cloth coordinates."""
    # Only the back panel has a different arrangement at the waist. The
    # long sprigs and large daisies appear on both drawings in the same order.
    facing = np.cos(theta)
    arc = np.mod(theta + math.pi / 2, math.pi) - math.pi / 2
    front = facing > 0
    middle = np.interp(row, RINGS[:, 0], RINGS[:, 1])
    width = np.interp(row, RINGS[:, 0], RINGS[:, 2])
    # Match the centre of the frontal projection, then open out the sides
    # before the projected texels compress at the silhouette.
    longitude = np.sin(arc) + 0.065 * arc**3
    x = (middle - crop[0] + width * longitude) * scale - 0.5
    lower = draped_row(row, facing) + 22 * ease(row, 2720, 2850)
    lower += 42 * ease(row, 2010, 2300) * (1 - ease(row, 2690, 2870) * 0.5) * ~front
    y = (lower - crop[1]) * scale - 0.5
    texel = sample(source, np.clip(x, 0, source.shape[1] - 2), np.clip(y, 0, source.shape[0] - 2))
    weight = motif_coverage(texel.reshape(-1, 4)).reshape(x.shape)
    # Keep the original painted outline on the silhouette only, and restore
    # the complete left blossom where the frontal illustration clipped it.
    left = (arc < -0.55) & (y > 229) & (y < 419)
    weight *= np.where(left & (texel[:, :, 0] > 0.70), 0, 1)
    weight *= 1 - ease(abs(longitude), 0.936, 0.978)
    weight *= (y < 644) | ((abs(x - 445) < 84) & (texel[:, :, 0] > 0.74))
    weight *= np.where(front, 1, ease(y, 237, 254))
    # On the rear branch the side study has a high leaf in place of
    # the small daisy. Do not copy the flower or its detached stem.
    weight *= front | (x < 501) | (y > 366) | (x > 670)
    colors = blend(colors, texel[:, :, :3], weight)
    stamp(
        colors,
        source,
        (arc + 0.874) * 207,
        (row - 2386 + 42 * ~front) * 0.47,
        (446, 649),
        (84, 60),
        "flower",
        -0.16,
    )
    rear = np.mod(theta, math.tau) - math.pi
    stamp(colors, source, (rear + 0.42) * 265, (row - 2080) * 0.70, (562, 294), (62, 49), "flower", 0.15)
    stamp(colors, source, (rear - 0.02) * 279, (row - 1995) * 1.04, (420, 148), (34, 65), "leaf", 0.7)
    # Follow the curved stem from the rear study to the upper leaf.
    path = np.clip((row - 2230) / 186, 0, 1)
    distance = abs(rear - 0.707 + 0.042 * np.sin(math.pi * path)) * (222 + 36 * path)
    stem = (1 - ease(distance - path, 0.85, 2.45)) * ease(row, 2230, 2240) * (1 - ease(row, 2405, 2416))
    colors = blend(colors, np.array([43, 91, 67]) / 255, stem)
    stamp(colors, source, (rear - 0.75) * 223, (row - 2170) * 0.69, (589, 485), (35, 72), "leaf", 0.33)
    # New panels under the arms. These two smaller flowers continue the
    # back study without copying any fingers or sleeve edges onto the skirt.
    stamp(colors, source, (theta - 1.42) * 393, (row - 2808) * 0.63, (455, 352), (45, 50), "flower", 0.17)
    stamp(colors, source, (theta + 1.66) * 367, (row - 2692) * 0.67, (562, 294), (62, 49), "flower", -0.33)
    return colors


def skirt_material(turn_material, pixels, data):
    skirt = data["parts"]["skirt"]
    ax, ay, width, height = skirt["atlas"]
    source = pixels[::-1][ay : ay + height, ax : ax + width]
    theta = np.linspace(-math.pi, math.pi, SIZE[0], dtype=np.float32)
    row = np.linspace(RINGS[0, 0], RINGS[-1, 0], SIZE[1], dtype=np.float32)[:, None]
    groove, rim, ink = folds(theta, row)
    side = np.sin(theta)
    light = 1 - 0.058 * side**2 + 0.013 * np.sin(3 * theta)
    light = light - 0.17 * np.exp(-(((row - 1940) / 31) ** 2))
    # Small gatherings immediately below the band alternate with longer,
    # broader pleats. Let only a few of these reach the hip.
    gathers = np.cos(18 * theta + 0.007 * row + 0.91 * np.sin(7 * theta))
    length = 81 + 42 * np.sin(5 * theta + 0.4)
    light -= 0.105 * np.maximum(gathers, 0) ** 2 * np.exp(-(((row - 1945) / length) ** 2))
    light += 0.028 * rim + 0.012 * np.sin(8 * theta - 0.003 * row)
    ground = blend(np.array([179, 206, 186]), np.array([198, 214, 197]), ease(row, 2325, 2515))
    ground = ground * light[..., None]
    # The high side of each fold catches a short warm wash where the
    # bell of the skirt turns out. Keep the flowers at their painted white.
    wash = rim**2 * np.exp(-(((row - 2505 - 95 * np.cos(7 * theta)) / 238) ** 2))
    ground += wash[..., None] * np.array([13, 9, 6])
    colors = print_fabric(ground / 255, source, theta, row, data["artScale"], skirt["crop"])
    # Cel edge and reflected jade green light on the concave side of a fold.
    shade = 0.092 * groove + 0.161 * ink
    shade *= 1 - 0.66 * ease(colors[:, :, 0], 0.76, 0.96)
    colors *= 1 - shade[..., None] * np.array([1.40, 0.81, 0.87])
    roll = 1 + 0.036 * np.exp(-(((row - 2950) / 5) ** 2)) - 0.62 * ease(row, 2952, 2958)
    colors *= roll[..., None]
    # The upper daisies cross the belt. Project the same native piece on
    # both sides of the join to avoid a second copy at the rear side seam.
    belt = band_colors(theta, row)
    x = (1920 + 240 * side - skirt["crop"][0]) * data["artScale"] - 0.5
    y = (draped_row(row, np.cos(theta)) - skirt["crop"][1]) * data["artScale"] - 0.5
    texel = sample(source, x, y)
    band = blend(belt, texel[:, :, :3], ease(np.cos(theta), 0.21, 0.57) * ease(texel[:, :, 3], 0.75, 0.99))
    colors = join_seam(blend(band, colors, ease(row, 1940, 1946)), row)
    atlas = np.ones((SIZE[1], SIZE[0], 4), dtype=np.float32)
    atlas[:, :, :3] = np.clip(colors, 0, 1)
    return painted_material(turn_material, "jupe", atlas)


def connect(cloth, upper, lower, u, top, bottom, *, lining=False):
    """Double the sampling near the scallops, without T-junctions."""
    split = len(lower) // len(upper)
    step = COUNT // len(upper)
    if split not in (1, 2) or len(upper) * split != len(lower):
        raise ValueError("Hem rings must match or double in size")

    def add(indices, uv):
        if lining:
            cloth.face(indices[::-1], 1)
        else:
            cloth.face(indices, 0, uv)

    for j in range(len(upper)):
        k = (j + 1) % len(upper)
        a, b, c, d = upper[j], lower[j * split], lower[k * split], upper[k]
        left, right = u[j * step], u[(j + 1) * step]
        if split == 1:
            add((a, b, c, d), [(left, top), (left, bottom), (right, bottom), (right, top)])
        else:
            mid = lower[j * split + 1]
            uv = (u[j * step + step // 2], bottom)
            add((a, b, mid), [(left, top), (left, bottom), uv])
            add((a, mid, d), [(left, top), uv, (right, top)])
            add((d, mid, c), [(right, top), uv, (right, bottom)])


def build_skirt(surface_class, rig, materials, pixels, data):
    cloth = surface_class("skirt")
    theta = -math.pi + (np.arange(COUNT) // SAMPLES + scallop_phase()) * math.tau / SCALLOPS
    x, y, depth = shape_rings(theta)
    u = (0.5 + (np.append(theta, math.pi) / math.tau + 0.5) * (SIZE[0] - 1)) / SIZE[0]
    v = (RINGS[:, 0] - RINGS[0, 0]) / (RINGS[-1, 0] - RINGS[0, 0])
    v = 1 - (0.5 + v * (SIZE[1] - 1)) / SIZE[1]
    previous = []
    for i, row in enumerate(RINGS[:, 0]):
        # Increase density twice, only near the rolled hem. Keep the
        # upper panels and the hidden lining light on the phone.
        samples = range(0, COUNT, 4 if row < 2770 else 2 if row < 2930 else 1)
        ring = [cloth.vertex(x[i, j], y[i, j], depth[i, j], (0.34, 0.47, 0.40)) for j in samples]
        if i == 0:
            crown = ring
        else:
            connect(cloth, previous, ring, u, v[i - 1], v[i])
        previous = ring

    # Turn the scallops under, follow the pleats back up to the waistband.
    # The skirt is a continuous hollow shell, independent of the two cuffs.
    start = len(cloth.points)
    for row, inset, tone in (
        (2960, 4, 1), (2956, 9, 1.23), (2860, 32, .78), (2700, 26, .68),
        (2540, 21, .60), (2380, 15, .55), (2300, 13, .52), (2220, 10, .49),
        (2140, 9, .47), (2070, 8, .45), (2020, 8, .44), (1985, 7, .42),
        (1962, 7, .41), (1940, 7, .40), (1934, 6, .39),
    ):
        i = np.searchsorted(RINGS[:, 0], row)
        inside = []
        step = 1 if row > 2860 else 2 if row == 2860 else 4
        for j in range(0, COUNT, step):
            a = theta[j]
            tint = np.array([83, 112, 98]) / 255 * tone * (1 + 0.09 * math.cos(8 * a))
            inside.append(
                cloth.vertex(x[i, j] - inset * math.sin(a), y[i, j], depth[i, j] - inset * math.cos(a), tint)
            )
        connect(cloth, inside, ring, u, v[i], v[-1], lining=True)
        ring = inside
    connect(cloth, crown, ring, u, v[0], v[1], lining=True)
    cloth.edit_groups.append(("Doublure", list(range(start, len(cloth.points)))))
    material = skirt_material(materials[2], pixels, data)
    return cloth.mesh(rig, (material, materials[1]))
