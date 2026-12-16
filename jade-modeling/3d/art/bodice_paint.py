"""Bake the r21 bodice and its two sleeves onto a continuous cloth material."""

import math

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


def draped_row(row, facing):
    """The r21 belt drops 40 drawing pixels from the hip to the centre front."""
    drop = 40 * np.maximum(facing, 0) ** 2 + 11 * np.minimum(facing, 0) ** 2
    return row + drop * ease(row, 1860, 1886) * (1 - ease(row, 1940, 2230))


def panel_v(row):
    """Reserve texels for the turn of the cloth over the belt."""
    return np.interp(row, [1143, 1860, 1870, 1886, 1950], [0, 0.827, 0.852, 0.916, 1])


def motif_coverage(texel, kind="both"):
    """Separate the two printing inks from the green fabric and its folds."""
    r, g, _b, alpha = texel.T
    blooms = ease(r - g, -0.049, 0.006) * ease(r, 0.75, 0.86)
    foliage = 1 - ease(g, 0.435, 0.535)
    ink = {"flower": blooms, "leaf": foliage, "both": np.maximum(blooms, foliage)}
    return ease(alpha, 0.81, 0.985) * ink[kind]


def stamp(colors, source, dx, dy, center, bounds, kind, rotation=0):
    """Transfer a complete r21 flower or leaf to a newly visible fabric panel."""
    c, s = math.cos(rotation), math.sin(rotation)
    x, y = dx * c + dy * s, -dx * s + dy * c
    room = np.minimum(bounds[0] - abs(x), bounds[1] - abs(y))
    if kind == "flower":
        room = np.minimum(room, 35 * (1.13 - (x / bounds[0]) ** 2 - (y / bounds[1]) ** 2))
    elif bounds[0] > bounds[1]:
        # A second leaf passes under the slanting tip in the r21 chest print.
        room = np.minimum(room, 25 - (y + 0.56 * x))
    mask = room > 0
    texel = sample(source, center[0] + x[mask], center[1] + y[mask])
    amount = motif_coverage(texel, kind) * ease(room[mask], 0, 3)
    colors[mask] = blend(colors[mask], texel[:, :3], amount)


def band_colors(theta, row):
    """One curved waistband and rolled edge shared by both cloth islands."""
    light = 0.96 + 0.052 * np.cos(theta) ** 2 + 0.021 * np.sin(theta)
    shade = light - 0.17 * np.exp(-(((row - 1887) / 11) ** 2))
    shade += 0.045 * np.exp(-(((row - 1933) / 5) ** 2))
    seam = np.exp(-(((row - 1886) / 2.0) ** 2)) + np.exp(-(((row - 1940) / 2.8) ** 2))
    return np.array([178, 205, 184], dtype=np.float32) / 255 * (shade - 0.61 * seam)[..., None]


def join_seam(colors, row):
    """Keep the ink line continuous across the two overlapping waist rings."""
    weight = ease(row, 1936.8, 1939.8) * (1 - ease(row, 1942.0, 1944.8))
    return blend(colors, np.array([54, 85, 69]) / 255, weight)


def panel_colors(panel, project, source):
    _, _, w, h = FRONT
    theta = np.linspace(-math.pi, math.pi, w, dtype=np.float32)
    side, facing = np.sin(theta), np.cos(theta)
    rows, centers, widths = np.asarray(panel, dtype=np.float32).T[:3]
    row = np.interp(np.linspace(0, 1, h), panel_v(rows), rows)[:, None]
    x = np.interp(row, rows, centers) + side * np.interp(row, rows, widths)
    y = draped_row(row, facing)
    # Fill the panel hidden by the arm in the original paintings. Soften
    # the fold below the armpit and carry the belt seam round the side.
    crease = np.exp(-(((y - 1560) / 180) ** 2) - (facing / 0.55) ** 2)
    gather = np.cos(14 * theta + 0.003 * y) * np.exp(-(((row - 1875) / 65) ** 2))
    shade = 1 - 0.18 * crease + 0.055 * gather - 0.09 * ease(row, 1820, 1886)
    shade += 0.022 * np.cos(6 * theta + 0.003 * y) + 0.018 * np.sin(theta)
    # Soft shadow from the bob and curved back facing below the nape.
    arc = np.mod(theta, math.tau) - math.pi
    back = ease(-facing, 0.04, 0.63)
    shoulder = np.exp(-(((row - 1300) / 220) ** 2))
    shade -= 0.13 * shoulder * back
    neckline = row - 1203 + 47 * arc**2
    shade -= 0.36 * np.exp(-((neckline / 2.2) ** 2)) * back
    shade += 0.036 * np.exp(-(((neckline + 15) / 12) ** 2)) * back
    # Drapes from armholes and the small darts beside the waist.
    flank = abs(arc)
    underarm = flank - 1.17 + 0.00086 * (row - 1450)
    shade -= 0.085 * np.exp(-((underarm / 0.11) ** 2) - ((row - 1570) / 123) ** 2)
    dart = flank - 0.72 - 0.0014 * (1885 - row)
    shade -= 0.115 * np.exp(-((dart / 0.074) ** 2) - ((row - 1850) / 95) ** 2)
    shade += 0.051 * np.exp(-(((dart + 0.14) / 0.11) ** 2) - ((row - 1810) / 120) ** 2)
    base = np.array([172, 201, 181], dtype=np.float32) / 255 * shade[..., None]
    # Rear flower sprig follows the side/back study. Its original 100 px
    # patch there is partly covered by the arms. Transfer r21's own ink.
    stamp(base, source, arc * 167, (row - 1771) * 0.60, (419, 317), (37, 28), "leaf", 1.09)
    stamp(base, source, (arc + 0.32) * 185, (row - 1680) * 0.73, (346, 269), (36, 36), "flower")
    stamp(base, source, (arc - 0.49) * 243, (row - 1804) * 1.02, (285, 427), (98, 97), "flower", -0.43)
    stamp(base, source, (arc + 0.48) * 106, (row - 1869) * 0.41, (419, 317), (41, 28), "leaf", 1.38)
    base = blend(base, band_colors(theta, row), ease(row, 1882, 1887))
    # The painted seam is slightly asymmetric. Register the source line
    # on the matching curved ring before blending into its two side seams.
    seam = np.interp(
        side,
        [-1, -0.91, -0.75, -0.53, -0.16, 0, 0.19, 0.4, 0.6, 0.75, 0.90, 1],
        [1886, 1896, 1907, 1917, 1925, 1926, 1926, 1923, 1919, 1912, 1901, 1888],
    )
    band = ease(row, 1861, 1882) * (1 - ease(row, 1891, 1936))
    front, alpha = project(x, y + band * (row - 1886 + seam - y))
    # The collar fades to transparent skin in the Live2D stack. Fill that
    # small exposed area from the neck, rather than bleeding green across it.
    collar = (abs(x - 1920) < 175) & (y < 1210) & (facing > 0)
    base[collar] = np.array([252, 235, 221]) / 255
    opacity = np.where(collar, ease(alpha, 0, 0.28), ease(alpha, 0.84, 0.99))
    side_fade = 0.08 * ease(row, 1855, 1886)
    colors = blend(base, front, ease(facing, 0.21 + side_fade, 0.57 + side_fade) * opacity)
    # Continue the seam beneath the flower on the front, even at grazing
    # angles where the lowest opacity samples have already left the drawing.
    # A thin cool seam rounds the torso where the sleeves meet the dress.
    # Split the reflected light from the fabric pressed under the arm.
    crest = np.interp(row,[1204,1235,1260,1300,1360,1420,1480,1550],
                          [1.32,1.18,1.17,1.22,1.33,1.46,1.55,1.57])
    seam = abs(theta)-crest
    side = ease(row,1207,1246)*(1-ease(row,1530,1620))
    line = np.exp(-((seam+.030)/.022)**2)*side
    bounce = np.exp(-((seam+.125)/.071)**2)*side
    colors = blend(colors, np.array([59,116,94])/255, .37*line)
    colors = blend(colors, np.array([214,234,216])/255, .36*bounce)
    return join_seam(colors, row)


def sleeve_tuck(angle, t):
    """Short diagonal crease under the shoulder, and its smaller return."""
    ridge = angle - 1.03 - 1.94 * (0.44 - t)
    tuck = np.exp(-((ridge / 0.24) ** 2) - ((t - 0.45) / 0.21) ** 2)
    tuck += 0.66 * np.exp(-(((ridge - 0.6) / 0.18) ** 2) - ((t - 0.44) / 0.105) ** 2)
    return tuck


# Read at matching shoulder cross-sections where the armhole meets the
# sleeve. Angles run from the front towards the outer arm on either side.
def armhole(t):
    return np.interp(t,[.10,.15,.20,.25,.30,.40,.50,.60,.70,.80,.90,1.],
                       [.90,.61,.47,.16,.03,-.12,-.26,-.45,-.56,-.65,-.76,-.83])


def folded_sleeve(angle,t):
    """Two diagonal folds trailing out from the underarm, in drawing units."""
    crease = angle + .302 + 1.05*(t-.56)
    outer = angle - .006 + 1.81*(t-.56)
    peak = np.exp(-((t-.58)/.19)**2)
    return (5.5*np.exp(-((crease+.02)/.11)**2) +
            3.8*np.exp(-((outer-.018)/.12)**2) -
            2.4*np.exp(-((outer+.16)/.14)**2)) * peak


def sleeve_ink(paint, angle, t):
    """The long seam and two triangular folds taper separately into the cuff."""
    def brush(knots, tone, weight, feather=.012):
        at, position, width = np.transpose(knots)
        center = np.interp(t,at,position)
        size = np.interp(t,at,width)
        amount = ease(size-abs(angle-center),-feather,feather) * ease(size,0,.018)
        return blend(paint,np.array(tone)/255,amount*weight)

    # A thin shoulder seam with a cool shadow on the inside and a broken
    # reflection. Its end turns away from the seam underneath the arm.
    seam = angle - armhole(t)
    upper = ease(t,.19,.31)*(1-ease(t,.58,.75))
    shadow = np.exp(-((seam-.034)/.076)**2) * upper
    light = np.exp(-((seam-.094)/.031)**2) * upper
    line = np.exp(-((seam-.047)/.012)**2) * upper
    paint = blend(paint,np.array([74,132,113])/255,.27*shadow)
    paint = blend(paint,np.array([209,229,212])/255,.58*light)
    paint = blend(paint,np.array([38,86,68])/255,.84*line)
    paint = brush([(.37,-.063,0),(.49,-.133,.029),(.574,-.277,.081),
                   (.676,-.456,.117),(.77,-.631,.044),(.86,-.75,0)],
                  [64,133,117],.67)
    paint = brush([(.43,-.07,0),(.53,-.147,.022),(.63,-.305,.047),
                   (.77,-.57,.013),(.81,-.711,0)], [34,88,77],.58)
    paint = brush([(.43,.198,0),(.55,.012,.026),(.63,-.098,.041),(.75,-.368,0)],
                  [87,147,127],.53)
    paint = brush([(.39,.069,0),(.52,-.031,.066),(.68,-.286,.057),(.789,-.526,0)],
                  [198,222,199],.38,.026)
    # A painted continuation of the side fold visible when walking around.
    paint = brush([(.44,2.284,0),(.59,2.42,.046),(.66,2.47,.055),(.82,2.576,0)],
                  [91,149,130],.43,.017)
    paint = brush([(.748,.089,0),(.818,.209,.123),(.892,.55,0)],
                  [137,181,160],.43,.017)
    hem = (.10 + .12*ease(-np.sin(angle),-.6,.5)) * ease(t,.84,.91)
    return blend(paint,np.array([123,166,141])/255,hem)


def sleeve_colors(sign, sections, project, contour, source):
    _, _, w, h = CUFFS[sign]
    angle = sign * np.linspace(-math.pi, math.pi, w, dtype=np.float32)
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    row = np.interp(t, np.linspace(0, 1, len(sections)), np.asarray(sections)[:, 0])
    # Register the original tapered lines between the real armhole and
    # the outer fold. The distance available on the drawing changes with
    # each sleeve section, especially at the top of the shoulder.
    slope = np.interp(t, np.linspace(0, 1, len(sections)), np.asarray(sections)[:, 5])
    y = row - slope*np.sin(angle) - 10*t*np.cos(angle)**2
    outer = np.interp(y, contour[:, 0], contour[:, 2 if sign > 0 else 1])
    seam = np.interp(y, [1189,1210,1250,1300,1350,1400,1425,1450,1490,1520,1570,1610],
        [363,375,367,352,335,320,312,309,309,308,302,295] if sign > 0 else
        [362,374,364,348,327,307,299,298,299,299,294,286])
    hinge = np.sin(armhole(t))
    fraction = (np.sin(angle)-hinge)/(1-hinge)
    inner = 1924 + sign * seam
    x = inner + (outer - inner - 4*sign) * np.clip(fraction-.028,-.08,1)
    front, alpha = project(x, y)
    fold = 0.045 * np.cos(5 * angle + t) + 0.024 * np.cos(9 * angle - 0.3 * t)
    shade = 0.984 + 0.038 * np.sin(angle) + fold * t - 0.05 * np.maximum(0, -np.sin(angle))
    drape = angle - 2.44 + 0.57 * (0.61 - t)
    shade -= 0.075 * np.exp(-((drape / 0.14) ** 2) - ((t - 0.63) / 0.34) ** 2)
    shade += 0.028 * np.exp(-(((drape - 0.28) / 0.26) ** 2) - ((t - 0.65) / 0.24) ** 2)
    shade -= 0.092 * sleeve_tuck(angle, t)
    shade += 0.061 * sleeve_tuck(angle + 0.29, t)
    shade += 0.028 * np.exp(-(((t - 0.965) / 0.023) ** 2))
    base = np.array([168, 198, 178], dtype=np.float32) / 255 * shade[..., None]
    colors = sleeve_ink(base, angle, t)
    # Finish the leaf's missing tip on the turned side. The stem, small
    # fork and main serration retain their original r21 brushwork.
    if sign > 0:
        center = 1479 - 34*(angle-.85)**2
        width = 17 * ease(angle,.48,.89) * (1-ease(angle,1.10,1.82))
        pigment = np.array([21,67,48])/255 * (1+.075*np.cos(8*angle))[...,None]
        colors = blend(colors,pigment,ease(width-abs(y-center),-1.7,1.7)*ease(width,0,2))
    weight = ease(angle-armhole(t),-.04,.012)*(1-ease(angle,1.08,1.45))
    weight *= ease(alpha,.9,.99)*ease(t,.14,.35)*(1-ease(t,.75,.88))
    colors = blend(colors, front, weight)
    # Cuff stitching follows the tilted rim, not the flat outline in the atlas.
    stitch = np.exp(-(((t - 0.91) / 0.006) ** 2))
    return colors * (1 - 0.38 * stitch - 0.23 * ease(t, 0.98, 1))[..., None]


def painted_material(turn_material, name, atlas):
    material = turn_material.copy()
    material.name = "Jade | " + name
    node = next(n for n in material.node_tree.nodes if n.type == "TEX_IMAGE")
    image = bpy.data.images.new("Jade " + name, width=atlas.shape[1], height=atlas.shape[0], alpha=False)
    image.pixels.foreach_set(atlas[::-1].ravel())
    image.pack()
    node.image = image
    return material


def cloth_material(turn_material, pixels, data, panel, sections):
    torso = data["parts"]["torso"]
    ax, ay = torso["atlas"][:2]
    ox, oy = torso["crop"][:2]

    def project(x, y):
        x = ax + (x - ox) * data["artScale"] - 0.5
        y = ay + (y - oy) * data["artScale"] - 0.5
        texel = sample(pixels[::-1], x, y)
        return texel[..., :3], texel[..., 3]

    atlas = np.ones((SIZE[1], SIZE[0], 4), dtype=np.float32)

    def store(island, colors):
        x, y, w, h = island
        atlas[y - 4 : y + h + 4, x - 4 : x + w + 4, :3] = np.pad(
            colors, ((4, 4), (4, 4), (0, 0)), mode="edge"
        )

    source = pixels[::-1][ay:, ax:]
    store(FRONT, panel_colors(panel, project, source))
    for sign, island in CUFFS.items():
        store(island, sleeve_colors(sign, sections, project, np.asarray(torso["sections"]), source))
    return painted_material(turn_material, "corsage et manches", atlas)
