"""Section curves for Jade's skull. Depth landmarks are in the profile drawing."""
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from turnaround import DEPTH_SCALE, axis, drawing_row
from portrait_atlas import (ATLAS_HEIGHT, ATLAS_WIDTH, HEAD_HEIGHT, NECK_HEIGHT, GUTTER,
                            NECK_WIDTH, arc_u, head_row, portrait_image)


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


@lru_cache(maxsize=4096)
def face_section(row):
    """Continuous orbital, malar and chin sections, in the drawing frame."""
    mid, radius, pole, temple, rear = cross_section(row)
    origin = axis(drawing_row(row))
    front_z, side_z, rear_z = ((origin - landmark) * DEPTH_SCALE
                              for landmark in (pole, temple, rear))
    # Ease the nasal tip and lip profile into a round, softly retracted chin.
    nose = 24 * math.exp(-((row - 857) / 28)**2)
    oral = smooth_ramp(820, 919, row) * (1 - smooth_ramp(958, 1004, row))
    chin = smooth_ramp(965, BOTTOM, row)
    cheek_plane = 175.8 + 14 * smooth_ramp(782, 871, row) - 19 * smooth_ramp(891, 966, row)
    weight = smooth_ramp(747, 784, row) * (1 - smooth_ramp(960, 985, row))
    front_z += weight * (cheek_plane + nose - front_z) - 15 * chin
    # Let the chin turn back as a whole below the lower lip. This avoids
    # a forward step when the oblique silhouette leaves the cheek pad.
    front_z -= 8 * smooth_ramp(947,993,row)
    side_z -= 15 * chin
    rear_z -= 15 * chin
    side_z += .24 * (front_z - side_z) * smooth_ramp(826, 968, row)
    # A common tangent through the lower lid avoids a step in the far cheek.
    eye = smooth_ramp(626, 712, row)
    cheek = smooth_ramp(808, 920, row)
    underside = smooth_ramp(936, 1019, row)
    power = 2 + eye * (16 - 6 * cheek) * (1 - underside)
    return mid, radius, front_z, side_z, rear_z, eye, nose, oral, underside, power


def depth(x, row, front=True):
    mid, radius, centre, temple, rear, eye, nose, oral, underside, power = face_section(float(row))
    side = min(radius, abs(x - mid))
    rel = side / radius
    if not front:
        return temple + (rear - temple) * math.sqrt(max(0, 1 - rel**2))
    # Place the iris on a gently inclined socket, then sweep the outer corner
    # into the temple. The arcs converge at right angles to the profile ring.
    rounding = 25 - 17 * oral
    # Recede the corners into the cheek instead of pushing the painted
    # mouth out onto the silhouette. Continue that slope across the pad.
    # A local dimple at the corner would fold the far cheek in three-quarter.
    corner = smooth_ramp(857, 922, row) * (1 - smooth_ramp(964, 1018, row))
    slope = (.28 + .03 * oral + .179 * corner) * (math.hypot(side, rounding) - rounding)
    falloff = (.00068 - .00052 * oral + .000215 * corner) * side**2
    bridge = nose * (1 - math.exp(-(side / 46)**2))
    guide = centre - eye * (1 - smooth_ramp(978, 1020, row)) * (slope + falloff + bridge)
    # A shallow pad under the lips separates the contact line from the chin
    # in profile, without introducing a hollow at the far corner.
    lip = 4.5 * math.exp(-((row - 931)/38)**2 - (side/68)**2)
    return temple + (guide + lip - temple) * math.sqrt(max(0, 1 - rel**power))


def texture_uv(longitude, row, neck=False):
    if neck:
        fraction = (row-NECK[0,0])/(NECK[-1,0]-NECK[0,0])
        v = HEAD_HEIGHT+GUTTER+fraction*(NECK_HEIGHT-1)
        u = GUTTER + longitude*(NECK_WIDTH-1)
    else:
        u = arc_u(longitude)*(ATLAS_WIDTH-1)
        v = head_row(row, TOP, BOTTOM)
    return ((.5 + u) / ATLAS_WIDTH,
            1-(.5+v) / ATLAS_HEIGHT)


def skin_material(materials):
    import bpy
    existing = bpy.data.materials.get("Jade | peau continue")
    if existing is not None:
        return existing
    material = materials[2].copy()
    material.name = "Jade | peau continue"
    next(n for n in material.node_tree.nodes if n.type == "TEX_IMAGE").image = portrait_image()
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
    return angle - math.copysign(math.radians(11) * lateral * height, signed)


def eye_x(x, row):
    """Transform a drawing landmark by the same longitude as its painted skin."""
    if not 645 < row < 845:
        return x
    mid, radius, *_ = cross_section(float(row))
    t = max(-1., min(1., (x - mid) / radius))
    angle = math.asin(t)
    return x + radius * (math.sin(eye_longitude(angle, row)) - t)


def eye_row(row):
    """Keep the sockets, tear, iris and lid aligned on the same shallow arc."""
    weight = smooth_ramp(645, 699, row) * (1 - smooth_ramp(823, 845, row))
    return row + weight * (6.2 - .014 * (row - 766))


def eye_surface(x, row, front=True):
    return depth(x, row, front)


def lip_surface(x, row):
    return depth(x, row)


def build_head(rig, materials, surface_class):
    material = skin_material(materials)
    surface = surface_class("head")
    # Keep all registration rings under the fringe shadow and on the face.
    # The covered upper dome only interpolates the original section curves.
    rows = np.unique(np.r_[np.arange(TOP, TOP+234,18),np.arange(TOP+234,BOTTOM,6),
                            SAGITTAL[:,0], SECTIONS[:,0], BOTTOM])
    count = 100
    for row in rows:
        mid, radius, *_ = cross_section(float(row))
        for j in range(count):
            angle = eye_longitude(math.tau*j/count, row)
            x = mid+radius*math.sin(angle)
            front = math.cos(angle) >= 0
            skin_depth = eye_surface(x, row, front)
            tip = max(0., (row - 990) / (BOTTOM - 990))
            surface.vertex(x, eye_row(row) - 2.4 * tip**3, skin_depth)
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
    return head, rows, count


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
    color.outputs[0].default_value = (.309,.132,.093,1.)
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
            thickness = (.00043 + .00055*min(1.,(row-rows[first])/180))*entry*depth_scale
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
