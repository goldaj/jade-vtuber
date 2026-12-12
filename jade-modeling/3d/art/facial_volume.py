"""Section curves for Jade's skull. Depth landmarks are in the profile drawing."""
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from turnaround import DEPTH_SCALE, axis, drawing_row


HERE = Path(__file__).parent
SECTIONS = np.asarray(json.loads((HERE / "profiles.json").read_bytes())["parts"]["head"]["sections"])
# Crown, forehead, brow, eye, nose, lips, mandibular angle and underside.
# Each row records native drawing Y, then profile X for the most anterior
# skin, the widest part of the cheek, and the back of the skull/jaw.
SAGITTAL = np.array([
    (322, 371, 372, 373), (354, 339, 371, 403), (405, 323, 375, 418),
    (475, 314, 377, 430), (565, 305, 380, 442), (640, 301, 382, 450),
    (688, 304, 382, 452), (748, 306, 382, 451), (797, 306, 383, 446),
    (825, 304, 382, 441), (844, 299, 380, 435), (856, 293.4, 377, 431),
    (868, 294.2, 375, 428), (886, 296.8, 373, 421), (913, 298.8, 369, 413),
    (925, 299, 367, 409), (940, 300.6, 362, 402), (962, 305.1, 355, 392),
    (991, 307.8, 343.5, 368), (1006, 308.4, 334, 350),
    (1015, 309.2, 326, 337), (1020, 310.6, 319, 327), (1024.23, 314.3, 316, 318),
])
CROWN = np.array([(322, 1), (354, 100), (405, 161), (475, 196), (565, 215),
                  (SECTIONS[0, 0], (SECTIONS[0, 2]-SECTIONS[0, 1])/2)])
TOP, BOTTOM = SAGITTAL[0, 0], SECTIONS[-1, 0]
ATLAS_WIDTH, HEAD_HEIGHT, NECK_HEIGHT, GUTTER = 2560, 704, 224, 8
ATLAS_HEIGHT = HEAD_HEIGHT+NECK_HEIGHT+GUTTER
NECK = np.asarray(json.loads((HERE / "profiles.json").read_bytes())["parts"]["neck"]["sections"])


def interpolate(keys, values, argument):
    """Monotone cubic sections keep the nose and the chin round at landmarks."""
    i = int(np.clip(np.searchsorted(keys, argument)-1, 0, len(keys)-2))
    slopes = np.diff(values) / np.diff(keys)
    def tangent(k):
        if k == 0 or k == len(keys)-1:
            return slopes[0 if k == 0 else -1]
        a, b = slopes[k-1], slopes[k]
        return 2*a*b/(a+b) if a*b > 0 else 0
    width = keys[i+1]-keys[i]
    t = np.clip((argument-keys[i])/width, 0, 1)
    return ((1+2*t)*(1-t)**2*values[i] + t*(1-t)**2*width*tangent(i)
            + t*t*(3-2*t)*values[i+1] - t*t*(1-t)*width*tangent(i+1))


@lru_cache(maxsize=4096)
def cross_section(row):
    pole, temple, rear = (interpolate(SAGITTAL[:,0], SAGITTAL[:,k], row) for k in (1, 2, 3))
    if row < SECTIONS[0,0]:
        radius = interpolate(CROWN[:,0], CROWN[:,1], row)
        mid = (SECTIONS[0,1] + SECTIONS[0,2]) / 2
    else:
        left, right = (np.interp(row, SECTIONS[:,0], SECTIONS[:,k]) for k in (1, 2))
        mid, radius = (left+right)/2, (right-left)/2
    return mid, radius, pole, temple, rear


def oral_band(row):
    """Blend the mouth section into the nose above and the chin below."""
    return smooth_ramp(854, 913, row) * (1 - smooth_ramp(940, 1004, row))


def depth(x, row, front=True):
    mid, radius, pole, temple, rear = cross_section(float(row))
    rel = min(1., abs((x-mid) / radius))
    normal = math.sqrt(max(0, 1-rel*rel))
    if front:
        # A small central nose, independent of the broad upper cheek.
        relief = 8.0 * math.exp(-((row-857)/25)**2)
        section_x = temple + (pole + relief - temple)*normal
        section_x -= relief * math.exp(-((x-mid)/38)**2)
        # Set the entire eye socket back without wrapping the pupil across a
        # steep cheek. The flatter patch keeps the far eye legible in 3/4.
        orbital = math.exp(-((row-757)/123)**4)
        rim = float(np.clip((rel-.80)/.20, 0, 1))
        orbital_x = (pole + 35*(1-normal) + 12*(1-math.exp(-(rel/.27)**2))
                     + (temple-pole-47)*rim*rim*(3-2*rim))
        section_x += orbital*(orbital_x-section_x)
        side_x = abs(x-mid)
        cheekbone = math.exp(-((side_x-132)/79)**2-((row-851)/55)**2)
        brow = math.exp(-((side_x-142)/76)**2-((row-704)/24)**2)
        section_x -= normal * (2.6*cheekbone + 1.8*brow)
        # Carry the cheek into the side of the mouth as one convex section.
        # A narrow depression at the commissure folds over itself in a 3/4 view.
        if 854 < row < 1004:
            # A rounded central arc lets the painted mouth turn into profile.
            # Both guides progress outwards to the same temple, with no lip groove.
            rounding = .19
            arc = (math.hypot(rel, rounding) - rounding) / (math.hypot(1, rounding) - rounding)
            centre = pole + 3.8
            oral_x = centre + (temple - centre) * (.52 * (1 - normal) + .48 * arc)
            section_x += oral_band(row) * (oral_x - section_x)
    else:
        section_x = temple + (rear-temple)*normal
    return (axis(drawing_row(row)) - section_x)*DEPTH_SCALE


def texture_uv(longitude, row, neck=False):
    if neck:
        fraction = (row-NECK[0,0])/(NECK[-1,0]-NECK[0,0])
        v = HEAD_HEIGHT+GUTTER+fraction*(NECK_HEIGHT-1)
    else:
        v = (row-TOP)/(BOTTOM-TOP)*(HEAD_HEIGHT-1)
    return ((.5 + longitude*(ATLAS_WIDTH-1)) / ATLAS_WIDTH,
            1-(.5+v) / ATLAS_HEIGHT)


def skin_material(materials):
    import bpy
    existing = bpy.data.materials.get("Jade | peau continue")
    if existing is not None:
        return existing
    material = materials[2].copy()
    material.name = "Jade | peau continue"
    image = bpy.data.images.load(str(HERE / "face-skin.png"))
    image.pack()
    next(n for n in material.node_tree.nodes if n.type == "TEX_IMAGE").image = image
    return material


def smooth_ramp(start, end, value):
    t = min(1., max(0., (value - start) / (end - start)))
    return t * t * (3 - 2 * t)


def eye_longitude(angle, row):
    """Lay the drawn outer canthus on the front of the temple, before its turn."""
    if not 645 < row < 845:
        return angle
    signed = math.remainder(angle, math.tau)
    degrees = abs(math.degrees(signed))
    lateral = smooth_ramp(56, 89, degrees) * (1 - smooth_ramp(90, 142, degrees))
    height = smooth_ramp(645, 699, row) * (1 - smooth_ramp(823, 845, row))
    return angle - math.copysign(math.radians(14) * lateral * height, signed)


def eye_x(x, row):
    """Transform a drawing landmark by the same longitude as its painted skin."""
    if not 645 < row < 845:
        return x
    mid, radius, *_ = cross_section(float(row))
    t = max(-1., min(1., (x - mid) / radius))
    angle = math.asin(t)
    return x + radius * (math.sin(eye_longitude(angle, row)) - t)


def eye_surface(x, row, front=True):
    """Seat the painted iris, white and lid on one softly curved orbital rim."""
    skin = depth(x, row, front)
    if not front or row <= 655 or row >= 845:
        return skin
    mid, radius, pole, *_ = cross_section(float(row))
    lateral = abs(x - mid)
    relative = lateral / radius
    # Keep the nasal bridge and the actual side of the skull. The ocular
    # surface crosses the eye opening in front of the steep temporal turn.
    across = smooth_ramp(28, 94, lateral) * (1 - smooth_ramp(.86, 1, relative))
    lower_lid = 822 - 36 * smooth_ramp(162, 209, lateral)
    vertical = smooth_ramp(655, 718, row) * (1 - smooth_ramp(lower_lid, 845, row))
    bridge = (axis(drawing_row(row)) - pole) * DEPTH_SCALE
    centre = lateral - 138
    guide = bridge - 20 - .46 * centre - .0012 * centre**2
    return skin + across * vertical * (guide - skin)


@lru_cache(maxsize=256)
def jaw_guides(row):
    """Front edge of the cheek pad and rear of its slice, in drawing units."""
    middle, radius, *_ = cross_section(row)
    # Protect the patch supporting the animated mouth. Below the lip, the
    # two guides meet naturally as the rings narrow under the chin.
    half_mouth = min(76., .76 * radius)
    front = min(depth(middle + half_mouth, row), depth(middle - half_mouth, row))
    return front, depth(middle, row, False)


def cheek_height(row):
    return smooth_ramp(846, 908, row) * (1 - smooth_ramp(947, 1012, row))


def cheek_width(side, radius, height):
    """Broaden the front of the cheek inside the fixed frontal silhouette."""
    return 34 * height * smooth_ramp(14, 108, side) * (1 - smooth_ramp(.50, 1, side/radius))


def mandibular_point(x, row, skin_depth, front_surface=True):
    """Round the lower jaw in depth, retaining its registered frontal width."""
    if row <= 846:
        return x, row, skin_depth
    front, rear = jaw_guides(float(row))
    span = front - rear
    if span > 0:
        # A monotone warp between the guides brings the sides forwards. It
        # preserves depth ordering across a whole slice, including the far cheek.
        t = min(1., max(0., (front - skin_depth) / span))
        fullness = .77 * smooth_ramp(846, 942, row)
        # Fade the jaw pad behind the mouth so it joins the lip arc tangentially.
        fullness *= 1 - .70 * oral_band(row) * (1 - smooth_ramp(.10, .45, t))
        skin_depth += fullness * span * t*t * (1 - t) / (t + .14)

    # Ease the underside back below the lip; every point of the ring follows
    # the same arc. A rounded terminal replaces the final straight taper.
    skin_depth -= 15 * smooth_ramp(972, BOTTOM, row)
    if front_surface and row < 1012:
        middle, radius, *_ = cross_section(float(row))
        side = abs(x - middle)
        height = cheek_height(row)
        x += math.copysign(cheek_width(side, radius, height), x - middle)
        skin_depth += 18 * height * smooth_ramp(19, 104, side) * (1 - smooth_ramp(.76, 1, side/radius))
    tip = max(0., (row - 990) / (BOTTOM - 990))
    row -= 9 * tip**3
    return x, row, skin_depth


def lip_surface(x, row):
    """Seat the native lip drawing at its registered frontal X on the sculpt."""
    middle, radius, *_ = cross_section(float(row))
    side, height = abs(x - middle), cheek_height(row)
    # Invert the monotone cheek-width guide from the midline to this lip sample.
    low, high = 0., side
    for _ in range(16):
        source = (low + high) / 2
        if source + cheek_width(source, radius, height) < side:
            low = source
        else:
            high = source
    source_x = middle + math.copysign((low + high) / 2, x - middle)
    return mandibular_point(source_x, row, depth(source_x, row))[2]


def build_head(rig, materials, surface_class):
    material = skin_material(materials)
    surface = surface_class("head")
    rows = np.unique(np.r_[np.arange(TOP, BOTTOM, 6), SAGITTAL[:,0], SECTIONS[:,0], BOTTOM])
    count = 100
    for row in rows:
        mid, radius, *_ = cross_section(float(row))
        for j in range(count):
            angle = eye_longitude(math.tau*j/count, row)
            x = mid+radius*math.sin(angle)
            front = math.cos(angle) >= 0
            skin_depth = eye_surface(x, row, front)
            surface.vertex(*mandibular_point(x, row, skin_depth, front))
    for i, (row, next_row) in enumerate(zip(rows, rows[1:])):
        for j in range(count):
            k = (j+1)%count
            ids = (i*count+j, (i+1)*count+j, (i+1)*count+k, i*count+k)
            coords = [texture_uv(u,y) for u,y in ((j/count,row),(j/count,next_row),
                                                    ((j+1)/count,next_row),((j+1)/count,row))]
            surface.face(ids, 0, coords)
    for base,row in ((0,TOP),((len(rows)-1)*count,BOTTOM)):
        ring = list(range(base,base+count))
        if base:
            ring.reverse()
        surface.face(ring, 0, [texture_uv(.5,row)]*count)
    head = surface.mesh(rig, (material,))
    jaw_ink(head, rig, rows, count, surface_class)
    return head


def jaw_ink(head, rig, rows, count, surface_class):
    """A tapered inverted hull continues the drawn jawline into strict profile."""
    import bpy
    ink = bpy.data.materials.new("Jade | trait de mâchoire")
    ink.use_nodes = True
    ink.use_backface_culling = True
    tree = ink.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    mix = tree.nodes.new("ShaderNodeMixShader")
    inverse = tree.nodes.new("ShaderNodeMath")
    inverse.operation = "SUBTRACT"
    inverse.inputs[0].default_value = 1
    tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Backfacing"], inverse.inputs[1])
    tree.links.new(inverse.outputs[0],mix.inputs[0])
    tree.links.new(tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[1])
    color = tree.nodes.new("ShaderNodeRGB")
    color.outputs[0].default_value = (.40,.212,.158,1.)
    tree.links.new(color.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],out.inputs["Surface"])
    hull = surface_class("head")
    first = int(np.searchsorted(rows, 796))
    # Keep authored landmarks. A regular sample almost coincident with one
    # (e.g. 958 and 958.08) makes a sliver that inverts when offset for ink.
    landmarks = np.unique(np.r_[SAGITTAL[:, 0], SECTIONS[:, 0]])
    ink_rings = []
    for i in range(first, len(rows)):
        distance = np.min(np.abs(landmarks - rows[i]))
        if rows[i] > 854 and 0 < distance < .5:
            continue
        ink_rings.append(i)
    for i in ink_rings:
        row = rows[i]
        for j in range(count):
            angle = math.tau*j/count
            vertex = head.data.vertices[i*count+j]
            depth_scale = .57+.43*max(0.,math.cos(angle))
            entry = np.clip((row-rows[first])/40,0,1)
            thickness = (.00048 + .00075*min(1.,(row-rows[first])/180))*entry*depth_scale
            hull.points.append(tuple(vertex.co+vertex.normal*thickness))
            hull.uv.append((0.,0.))
            hull.pigment.append((1.,1.,1.))
            hull.weights.append({"head":1.})
    for i, ring in enumerate(ink_rings[:-1]):
        for j in range(count):
            k = (j+1)%count
            # The front of the ink hull is only for the jaw. If it crosses
            # the lower lid its backfaces leave stray brown dots on the cheek.
            if rows[ring] < 846 and math.cos(math.tau*(j+.5)/count) > 0:
                continue
            hull.face((i*count+k,(i+1)*count+k,(i+1)*count+j,i*count+j))
    hull.face(tuple(range((len(ink_rings)-1)*count, len(ink_rings)*count)))
    obj = hull.mesh(rig,(ink,))
    obj.name = "Trait du menton et des joues"
