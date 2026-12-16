"""Build the editable, metre-scale Jade fitting model. Run inside Blender 4.5 LTS."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from limb_sculpt import build_arm, build_lower_body
from bodice import build_bodice
from skirt import build_skirt
import hair_sculpt
from lock_art import LockPalette
import fringe_tips
from fringe_shade import tint_portrait, tint_shoulders, tint_skirt
from portrait_atlas import portrait_image
import front_paint
from turnaround import DEPTH_SCALE, drawing_row, section, axis
from facial_volume import build_head, depth as cranium, eye_surface, lip_surface, skin_material, texture_uv as skin_uv
from motion_rig import fit_open_lips, register_drape, register_face, register_hair, lip_contact
TURN = json.loads((HERE / "turnaround-uv.json").read_text(encoding="utf-8-sig"))
DATA = json.loads((HERE / "profiles.json").read_text(encoding="utf-8-sig"))
PART = DATA["parts"]
if hashlib.sha256((HERE / "paint.png").read_bytes()).hexdigest() != DATA["atlasSHA256"]:
    raise ValueError("paint.png does not match the stored orthographic profiles")
FLOOR = max(PART[n]["sections"][-1][0] for n in ("upperLeg.L", "upperLeg.R"))
TOP = PART["fringe"]["sections"][0][0]
UNIT = 1.30 / (FLOOR - TOP)
TAU = math.tau


def xyz(x, row, depth):
    return ((x - 1920) * UNIT, -depth * UNIT, (FLOOR - row) * UNIT)


def ease_between(value, start, end):
    weight = max(0.0, min(1.0, (value - start) / (end - start)))
    return weight * weight * (3 - 2 * weight)


def uv(name, x, row):
    p = PART[name]
    ax, ay, width, height = p["atlas"]
    cx, cy = p["crop"][:2]
    scale = DATA["artScale"]
    size = DATA["atlasSize"]
    u = min(width - .5, max(.5, (x - cx) * scale))
    v = min(height - .5, max(.5, (row - cy) * scale))
    return ((ax + u) / size, 1 - (ay + v) / size)


def weight_pair(row, center, span, top, bottom):
    t = max(0, min(1, (row - center + span) / (2 * span)))
    return {top: 1 - t, bottom: t}


def weights(part, row):
    side = part[-2:]
    if part.startswith("upperArm"):
        if row < 1720:
            return weight_pair(row, 1560, 120, "chest", "upperArm" + side)
        if row < 2260:
            return weight_pair(row, 2020, 125, "upperArm" + side, "lowerArm" + side)
        return weight_pair(row, 2480, 80, "lowerArm" + side, "hand" + side)
    if part.startswith("upperLeg"):
        if row < 4120:
            return weight_pair(row, 3550, 185, "upperLeg" + side, "lowerLeg" + side)
        return weight_pair(row, 4430, 115, "lowerLeg" + side, "foot" + side)
    if part == "torso":
        # The cloth below row 1860 is sewn into the fixed waistband.
        return weight_pair(row, 1615, 245, "chest", "spine")
    if part == "neck":
        return weight_pair(row, 1120, 125, "neck", "chest")
    if part == "skirt":
        return weight_pair(row, 2080, 160, "hips", "skirt")
    if part == "hairBack":
        # Let the longer lengths settle on the back of the shoulders
        # while the neck turns. Delay the fall slightly behind the front.
        chest = .87 * ease_between(row, 898, 1325)
        return {"head": 1-chest, "chest": chest}
    if part.startswith("hair."):
        # Transfer the turn into a bend before the first point of contact.
        # The white ends should slide on the blouse, never sweep through it.
        chest = .87 * ease_between(row, 864, 1112)
        moving = ease_between(row, 755, 945) * (1-chest)
        return {"chest":chest, "head":1-chest-moving, part:moving}
    if part == "fringe" or part in ("head", "mouth") or part.startswith("lid."):
        return {"head": 1}
    if part.startswith("ear."):
        return weight_pair(row, 590, 90, "head", part)
    return {part: 1}


def skeleton():
    arm = bpy.data.armatures.new("Jade")
    ob = bpy.data.objects.new("Jade rig", arm)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, a, b, parent=None):
        e = arm.edit_bones.new(name)
        e.head = xyz(*a)
        e.tail = xyz(*b)
        if parent:
            e.parent = arm.edit_bones[parent]

    bone("hips", (1920,2000,0), (1920,1760,0))
    bone("spine", (1920,1760,0), (1920,1480,0), "hips")
    bone("chest", (1920,1480,0), (1920,1160,0), "spine")
    bone("neck", (1920,1160,0), (1920,990,0), "chest")
    bone("head", (1920,990,0), (1920,420,0), "neck")
    bone("skirt", (1920,2010,0), (1920,2790,0), "hips")
    for side, sign in [(".L",1),(".R",-1)]:
        def point(dx, y, d=0):
            return 1920 + sign * dx, y, d
        bone("ear" + side, point(320,530), point(570,670), "head")
        bone("hair" + side, point(280,810,50), point(285,1270,80), "head")
        bone("brow" + side, point(160,665,150), point(190,638,155), "head")
        elbow = point(430 if sign > 0 else 437, 2020, -68)
        wrist = point(545 if sign > 0 else 573, 2480, 120)
        bone("upperArm" + side, point(371,1335,-80), elbow, "chest")
        bone("lowerArm" + side, elbow, wrist, "upperArm" + side)
        bone("hand" + side, wrist, point(623 if sign > 0 else 660,2835,194), "lowerArm" + side)
        bone("upperLeg" + side, point(175,2130), point(135,3550), "hips")
        bone("lowerLeg" + side, point(135,3550), point(160,4420), "upperLeg" + side)
        bone("foot" + side, point(160,4420), point(160,4690,115), "lowerLeg" + side)
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.display_type = "STICK"
    return ob


def materials():
    tex = bpy.data.images.load(str(HERE / "paint.png"))
    tex.name = "Jade master paint"
    tex.pack()
    paint = bpy.data.materials.new("Jade | dessin projeté")
    paint.use_nodes = True
    tree = paint.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    switch = tree.nodes.new("ShaderNodeMixShader")
    image = tree.nodes.new("ShaderNodeTexImage")
    image.image = tex
    threshold = tree.nodes.new("ShaderNodeMath")
    threshold.operation = "GREATER_THAN"
    threshold.inputs[1].default_value = .38
    tree.links.new(image.outputs["Alpha"], threshold.inputs[0])
    tree.links.new(threshold.outputs[0], switch.inputs[0])
    tree.links.new(tree.nodes.new("ShaderNodeBsdfTransparent").outputs[0], switch.inputs[1])
    tree.links.new(image.outputs["Color"], switch.inputs[2])
    tree.links.new(switch.outputs[0], output.inputs["Surface"])
    back = bpy.data.materials.new("Jade | étude du revers")
    back.use_nodes = True
    back.node_tree.nodes.clear()
    output = back.node_tree.nodes.new("ShaderNodeOutputMaterial")
    color = back.node_tree.nodes.new("ShaderNodeVertexColor")
    color.layer_name = "Pigment"
    back.node_tree.links.new(color.outputs["Color"], output.inputs["Surface"])
    turn = bpy.data.materials.new("Jade | peinture de profil et de dos")
    turn.use_nodes=True
    turn.node_tree.nodes.clear()
    out=turn.node_tree.nodes.new("ShaderNodeOutputMaterial")
    node=turn.node_tree.nodes.new("ShaderNodeTexImage")
    node.image=bpy.data.images.load(str(HERE/"turnaround-atlas.jpg"))
    node.image.pack()
    turn.node_tree.links.new(node.outputs["Color"],out.inputs["Surface"])
    return paint, back, turn


class Surface:
    def __init__(self, part):
        self.part = part
        self.points = []
        self.faces = []
        self.material = []
        self.face_uv = []
        self.uv = []
        self.pigment = []
        self.weights = []
        self.edit_groups = []

    def vertex(self, x, y, depth, pigment=(1,1,1), *, binding=None):
        self.points.append(xyz(x,y,depth))
        # Untextured cloth can bridge parts with different source atlases.
        self.uv.append(uv(self.part, x, y) if binding is None else (0, 0))
        self.pigment.append(pigment)
        self.weights.append(weights(self.part, y) if binding is None else binding)
        return len(self.points) - 1

    def paint_coords(self):
        if self.part in front_paint.ORIGIN:
            return front_paint.remap(self.part, self.uv, DATA)
        return self.uv

    def attach(self, region):
        """Keep the original paint mapping when sewing separate patterns."""
        offset = len(self.points)
        self.points.extend(region.points)
        self.uv.extend(region.paint_coords())
        self.pigment.extend(region.pigment)
        self.weights.extend(region.weights)
        self.material.extend(region.material)
        self.face_uv.extend(region.face_uv)
        self.faces.extend(tuple(offset + i for i in face) for face in region.faces)
        for group, ids in region.edit_groups:
            self.edit_groups.append((group, [offset + i for i in ids]))
        return offset

    def face(self, poly, material=0, corner_uv=None):
        self.face_uv.append(corner_uv)
        self.faces.append(poly)
        self.material.append(material)

    def mesh(self, rig, mats):
        mesh = bpy.data.meshes.new("Jade | " + self.part)
        points = self.points
        if self.part in ("hairBack","fringe"):
            points = hair_sculpt.fit_crown(points, UNIT, FLOOR)
        mesh.from_pydata(points, [], self.faces)
        mesh.update()
        ob = bpy.data.objects.new(self.part + " | paint", mesh)
        bpy.context.collection.objects.link(ob)
        for mat in mats:
            mesh.materials.append(mat)
        mesh.uv_layers.new(name="Drawing coordinates")
        colors = mesh.color_attributes.new(name="Pigment", type="BYTE_COLOR", domain="CORNER")
        tex_uv = mesh.uv_layers['Drawing coordinates']
        paint = self.paint_coords()
        for face, mat, corner_uv in zip(mesh.polygons, self.material, self.face_uv):
            face.material_index = mat
            face.use_smooth = True
            for corner,idx in enumerate(face.loop_indices):
                vi = mesh.loops[idx].vertex_index
                tex_uv.data[idx].uv = corner_uv[corner] if corner_uv else paint[vi]
                colors.data[idx].color_srgb = (*self.pigment[vi], 1) if mat == 1 else (1,1,1,1)
        groups = {}
        for vi, assignments in enumerate(self.weights):
            for name, weight in assignments.items():
                if weight <= 0:
                    continue
                if name not in groups:
                    groups[name] = ob.vertex_groups.new(name=name)
                groups[name].add([vi], weight, "REPLACE")
        # Non-bone groups are selection sets for artists in the editable
        # Blender source. Their vertices retain the original armature weights.
        for label, vertices in self.edit_groups:
            ob.vertex_groups.new(name=label).add(vertices, 1, "REPLACE")
        ob.parent = rig
        mod = ob.modifiers.new("Jade rig", "ARMATURE")
        mod.object = rig
        return ob


def turn_uv(part, longitude, row):
    x,y,w,h,top,bottom=TURN["rings"][part]
    aw,ah=TURN["size"]
    v=float(np.clip((row-top)/(bottom-top),0,1))
    return ((x+.5+longitude*(w-1))/aw,1-(y+.5+v*(h-1))/ah)


def depth_at(part, x, y, a, rx, mid):
    c = math.cos(a)
    if part == "neck":
        sy = drawing_row(y)
        anterior = (axis(sy)-np.interp(y,[907,990,1050,1150,1240,1348],
                                           [345,346,346,341,332,325]))*DEPTH_SCALE
        posterior = (axis(sy)-np.interp(y,[907,990,1080,1210,1348],
                                            [395,384,379,386,397]))*DEPTH_SCALE
        return (anterior+posterior)*.5+(anterior-posterior)*c*.5
    family="arm" if "Arm" in part else "leg" if "Leg" in part else part
    sy=drawing_row(y)
    front,rear,_,_=section(family,sy)
    center=(front+rear)/2
    radius=(rear-front)/2
    return (axis(sy)-center+radius*c)*DEPTH_SCALE


def sleeve_shadow(row, outer, front):
    """Warm triangular cast from the diagonal cuff onto the arm."""
    at = row + 37*outer + 5*front
    light = ease_between(at, 1615, 1627)
    dark = np.array([213, 146, 132]) + 6*outer + 5*front + 18*ease_between(at, 1568, 1638)
    warm = dark * (1-light) + np.array([255, 227, 211])*light
    return tuple(warm / 255)


def build_neck(rig, mats):
    # The entire neck uses the continuous portrait atlas.
    data = PART["neck"]["sections"]
    sections = data[::3]
    if sections[-1][0] != data[-1][0]:
        sections = sections + [data[-1]]
    s = Surface("neck")
    count = 40
    for row, left, right, r,g,b in sections:
        rx = max(.5, (right-left)*.5)
        mid = (left+right)*.5
        for j in range(count):
            angle = TAU*j/count
            x = mid + rx*math.sin(angle)
            d = depth_at("neck", x, row, angle, rx, mid)
            shade = .91 + .045*math.sin(angle)
            tint = np.array([r,g,b], dtype=float)
            s.vertex(x,row,d,tuple(np.clip(tint*shade/255,0,1)))
    for i in range(len(sections)-1):
        for j in range(count):
            k = (j+1)%count
            ids=(i*count+j,(i+1)*count+j,(i+1)*count+k,i*count+k)
            u,v = j/count,(j+1)/count
            a,b = sections[i][0],sections[i+1][0]
            s.face(ids,0,[skin_uv(u,a,True),skin_uv(u,b,True),skin_uv(v,b,True),skin_uv(v,a,True)])
    for i in [0,len(sections)-1]:
        ids = range(count) if i == 0 else reversed(range(count))
        s.face(tuple(i*count+j for j in ids), 1)
    return s.mesh(rig,(skin_material(mats),*mats[1:]))


def build_fringe(rig, mats, pixels, atlas):
    part = "fringe"
    # Clip each lattice triangle at the alpha contour. Both the front and
    # the return follow each painted lock, including gaps between strands.
    # An extrusion of a whole horizontal span would bridge these empty gaps.
    ax,ay,w,h = PART[part]["atlas"]
    rgba = pixels[::-1][ay:ay+h,ax:ax+w]
    cx,cy = PART[part]["crop"][:2]
    alpha = rgba[:,:,3].copy()
    xx = np.abs(cx+(np.arange(w)+.5)/DATA["artScale"]-1920)
    yy = cy+(np.arange(h)+.5)/DATA["artScale"]
    # The detached ahoge receives its own swept cross-sections. Trim the
    # tiny detached patches originally hidden by the ear in the flat art.
    boundary=np.interp(yy,[234,332,415,512,576,628,680,716,750],
                          [123,201,245,261,265,261,241,222,193])
    # A signed distance is interpolated at the clipping threshold. A binary
    # mask along this oblique line produced a saw edge at every grid step.
    # Embed the curved top seam inside the scalp instead of projecting a
    # rectangular fragment of the painted curl above the actual 3D parting.
    boundary = np.minimum(boundary, np.interp(yy, hair_sculpt.CAP[:,0], hair_sculpt.CAP[:,1]) - 8)
    # Let the outer sliver taper above each lash with a clean continuous
    # edge, including the part normally hidden behind the brow.
    inner = np.interp(yy,[600,638,662,683,702,718,740],[125,141,156,166,181,198,229])
    inner_margin = xx[None,:] - inner[:,None]
    inner_margin += (cx+(np.arange(w)[None,:]+.5)/DATA["artScale"] > 1920) * 4
    temple = np.maximum(139-xx[None,:],inner_margin)
    margin = np.minimum(boundary[:,None] - xx[None,:], (740-yy)[:,None])
    margin = np.minimum(margin, np.maximum(604-yy[:,None], temple))
    alpha = np.minimum(alpha, .45 + margin/18)
    alpha[yy < 243] = 0
    fringe_tips.trim_backing(alpha)

    # A thin painted edge and a rounded centre make the lock taper in depth
    # as well as in silhouette. Inset rings approximate distance to alpha
    # without any package beyond Blender's numpy.
    solid_mask = alpha > .45
    distance = np.zeros_like(alpha)
    for _ in range(14):
        distance += solid_mask
        padded = np.pad(solid_mask, 1)
        solid_mask = (solid_mask & padded[1:-1,:-2] & padded[1:-1,2:]
                      & padded[:-2,1:-1] & padded[2:,1:-1])
    stride = 5
    cols = list(range(0,w-1,stride))+[w-1]
    rows = list(range(0,h-1,stride))+[h-1]
    coords = [(px,py,float(alpha[py,px])) for py in rows for px in cols]
    s = Surface(part)
    surf_indices = {}
    borders = {}
    thickness = 28

    def index(px,py):
        key = round(px*128),round(py*128)
        if key in surf_indices:
            return surf_indices[key]
        x,y = cx+(px+.5)/DATA["artScale"],cy+(py+.5)/DATA["artScale"]
        d = hair_sculpt.fringe_depth(x,y,cranium)
        # Recess the supporting sheet *before* it ends. The moving locks
        # emerge tangentially and cover the support across the entire seam.
        support = (1-ease_between(abs(x-1920),110,149))*ease_between(y,528,609)
        d -= 22 * support
        # Give each side strip its own opaque pigment from the nearest
        # interior pixels. Edge UVs would alternate between alpha and paint.
        ix,iy=round(px),round(py)
        sample=rgba[max(0,iy-3):iy+4,max(0,ix-3):ix+4]
        solid=sample[sample[:,:,3]>.75,:3]
        if len(solid):
            # Blender exposes the byte image samples in its encoded space.
            # Pigment is assigned with color_srgb, so no second transfer here.
            tint=np.median(solid,axis=0)
        else:
            tint=np.array([.35,.49,.28])
        front = s.vertex(x,y,d,tuple(np.clip(tint*.94,0,1)))
        center_x=(PART[part]["crop"][0]+PART[part]["crop"][2])*.5
        taper=.65+.35*math.sin(math.pi*min(1,max(0,py/max(1,h-1))))
        edge = ease_between(float(distance[iy,ix]), 0, 14)
        wall = (2.5 + (thickness-2.5)*edge) * taper
        inner_x = x + .018*edge*ease_between(y,274,354)*(center_x-x)
        back = s.vertex(x,y,d-wall,tuple(np.clip(tint*.85,0,1)))
        s.points[back] = xyz(inner_x,y,d-wall)
        surf_indices[key] = front
        return front

    def clip(a,b,c):
        inp = [coords[a],coords[b],coords[c]]
        poly = []
        last = inp[-1]
        threshold=.45
        for p in inp:
            if (last[2] >= threshold) != (p[2] >= threshold):
                f = (threshold-last[2])/(p[2]-last[2])
                poly.append(index(last[0]+f*(p[0]-last[0]),last[1]+f*(p[1]-last[1])))
            if p[2]>=threshold:
                poly.append(index(p[0],p[1]))
            last=p
        # At a threshold crossing, the generated point can coincide with
        # an existing corner. A repeated vertex makes Blender drop a whole
        # half-cell from the exported shell and leaves a pinhole at the brow.
        poly = list(dict.fromkeys(poly))
        if len(poly)<3:
            return
        # At the parting, depth turns very quickly. Split both sides on
        # the same diagonal so the return cannot poke through the front.
        for j in range(1,len(poly)-1):
            tri = (poly[0],poly[j],poly[j+1])
            s.face(tri)
            s.face(tuple(v+1 for v in reversed(tri)))
        for a,b in zip(poly,poly[1:]+poly[:1]):
            edge=tuple(sorted((a,b)))
            if edge in borders:
                del borders[edge]
            else:
                borders[edge]=(a,b)

    n=len(cols)
    for iy in range(len(rows)-1):
        for ix in range(n-1):
            v=iy*n+ix
            clip(v,v+n,v+n+1)
            clip(v,v+n+1,v+1)
    for a,b in borders.values():
        s.face((b,a,a+1,b+1),1)
    groups = fringe_tips.add_tips(s, rgba, (cx,cy), DATA["artScale"],
                                  lambda x,y: hair_sculpt.fringe_depth(x,y,cranium))
    hair_sculpt.add_curl(s,atlas)
    hair_sculpt.temple_bangs(s,1,atlas)
    hair_sculpt.temple_bangs(s,-1,atlas)
    fringe = s.mesh(rig,mats)
    for side,rings in groups.items():
        group = fringe.vertex_groups.new(name="fringeTip"+side)
        for weight,ring in rings:
            group.add(ring, weight, "REPLACE")
    return fringe


def face_detail(part, rig, mats):
    from portrait_atlas import BROW_OFFSET, detail_materials, detail_uv
    mats = detail_materials(mats)
    x0,y0,x1,y1 = PART[part]["crop"]
    if part.startswith("lid."):
        from motion_rig import register_lid
        return register_lid(part, PART[part]["crop"], rig, mats, Surface, eye_surface, xyz)
    surface = Surface(part)
    morph = part == "mouth"
    support = lip_surface if morph else cranium
    nx,ny = (42,15) if morph else (16,8)
    deployed = []
    for i in range(ny+1):
        row = y0 + i/ny*(y1-y0)
        for j in range(nx+1):
            if morph:
                # The actual 2D lip opening measures 73 x 40 drawing units.
                # Preserve the shorter upper arc and curve through each
                # corner. No rectangular transparent flap travels with it.
                arc = (math.pi - .018)*(j/nx-.5)
                x = 1922.5 + 36.5*math.sin(arc)
                row = 939.4 + (39.8*i/ny - 13.45)*math.cos(arc)
            else:
                x = x0 + j/nx*(x1-x0)
            at = lip_contact(x) if morph else row + BROW_OFFSET
            d = support(x,at) + (1.8 if morph else 5)
            if part.startswith("brow."):
                # The native drawing shows fine eyebrow strokes through the
                # anterior bangs. Follow that curved surface in three dimensions.
                d = max(d,hair_sculpt.fringe_depth(x,at,cranium)+4)
            idx = surface.vertex(x,at,d)
            surface.uv[idx] = detail_uv(part, PART[part]["crop"], x, row)
            if morph:
                deployed.append(xyz(x,row,support(x,row)+1.8))
    for i in range(ny):
        for j in range(nx):
            v = i*(nx+1)+j
            surface.face((v,v+nx+1,v+nx+2,v+1))
    ob = surface.mesh(rig,mats)
    if morph:
        ob.shape_key_add(name="Basis")
        key = ob.shape_key_add(name="mouthOpen")
        for v,co in zip(key.data,deployed):
            v.co=co
    return ob


def camera(scene, angle, full=False):
    target = Vector((0,0,(1.30/2 if full else (FLOOR-786)*UNIT)))
    cam=scene.camera
    d=2.2
    rad=math.radians(angle)
    cam.location = target + Vector((d*math.sin(rad),-d*math.cos(rad),0))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale = 1.38 if full else .48


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True,help="staging directory for the neutral sources")
    parser.add_argument("--review",type=Path)
    opt = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    opt.out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene=bpy.context.scene
    scene["jade_status"]="provisional"
    scene["jade_art"]="Peinture frontale Jade r21 mobile et dessin d'étude profil/dos du 11 décembre 2026"
    rig=skeleton()
    mats=materials()
    size=DATA['atlasSize']
    pixels=np.empty(size*size*4,dtype=np.float32)
    bpy.data.images['Jade master paint'].pixels.foreach_get(pixels)
    pixels=pixels.reshape(size,size,4)
    front_paint.separate_forehead(pixels,DATA)
    compact=front_paint.compact_material(mats,pixels,DATA)
    hair_mats=hair_sculpt.brush_material(compact)
    locks=LockPalette(pixels,DATA)
    w, h = TURN["size"]
    reverse = np.empty((h,w,4), dtype=np.float32)
    next(n.image for n in mats[2].node_tree.nodes if n.type == "TEX_IMAGE").pixels.foreach_get(reverse.ravel())
    for part in PART:
        print('Building', part, flush=True)
        if part.startswith(("lid.","brow.")) or part == "mouth":
            detail = face_detail(part,rig,mats)
            if part == "mouth":
                fit_open_lips(detail, lip_surface, xyz, UNIT, FLOOR)
        elif part == "head":
            head, head_rows, head_count = build_head(rig,mats,Surface)
        elif part.startswith("ear."):
            hair_sculpt.ear(part,Surface,rig,hair_mats,locks)
        elif part=="hairBack":
            hair_sculpt.layered_hair(Surface,rig,hair_mats,locks)
        elif part.startswith("hair."):
            side = hair_sculpt.side_locks(part,Surface,rig,hair_mats,locks)
            register_drape(side, UNIT, FLOOR)
        elif part=="fringe":
            fringe = build_fringe(rig,hair_mats,pixels,locks)
        elif part == "torso":
            bodice = build_bodice(Surface, rig, mats, pixels, DATA)
        elif part == "skirt":
            skirt = build_skirt(Surface, rig, mats, pixels, DATA)
        elif part.startswith("upperArm"):
            build_arm(Surface(part), rig, compact, PART[part]["sections"], depth_at,
                      sleeve_shadow, uv, turn_uv, pixels, reverse, FLOOR, UNIT)
        elif part == "upperLeg.L":
            build_lower_body(Surface, rig, compact, PART, depth_at, uv, turn_uv, pixels, reverse, FLOOR, UNIT)
        elif part == "upperLeg.R":
            continue  # Both legs belong to the same sewn surface.
        elif part == "neck":
            build_neck(rig,mats)
        else:
            raise ValueError(f"No Jade geometry for {part}")
    locks.assign(hair_mats[3])
    tint_portrait(head, fringe, portrait_image(), head_rows, head_count)
    tint_shoulders(bodice, [bpy.data.objects[part+" | paint"] for part in ("hair.L","hair.R","hairBack")])
    tint_skirt(skirt, [bpy.data.objects[part+" | paint"] for part in ("upperArm.L","upperArm.R")])
    register_face(rig, mats, Surface, eye_surface, xyz)
    for hair, controls in (
        ("fringe", ("hairCenterLeft", "hairCenterRight", "hairAhoge")),
        ("hairBack", ("hairBackTips",)),
    ):
        register_hair(bpy.data.objects[hair + " | paint"], UNIT, FLOOR, controls)
    hair_sculpt.crown(Surface,rig,mats)
    bpy.ops.object.select_all(action="DESELECT")
    scene.unit_settings.system="METRIC"
    scene.world=bpy.data.worlds.new("Neutral proof")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.82,.78,.70,1)
    scene.view_settings.view_transform="Standard"
    scene.render.engine="CYCLES"
    scene.cycles.samples=6
    scene.cycles.use_denoising=False
    scene.render.threads_mode="FIXED"
    scene.render.threads=6
    scene.render.resolution_percentage=100
    scene.render.resolution_x=560
    scene.render.resolution_y=560
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    cam=bpy.data.cameras.new("Portrait orthographique")
    cam.type="ORTHO"
    scene.camera=bpy.data.objects.new("Caméra de recette",cam)
    bpy.context.collection.objects.link(scene.camera)
    camera(scene,0,True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view=area.spaces.active
                view.shading.type="MATERIAL"
                view.overlay.show_overlays=False
                view.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
                view.region_3d.view_location=(0,0,.65)
                view.region_3d.view_distance=1.86
                view.region_3d.view_perspective="ORTHO"
    # Keep desktop tools and other scene cameras out of the glTF asset.
    bpy.ops.export_scene.gltf(filepath=str(opt.out/"jade-neutral.glb"),export_format="GLB",
                              export_cameras=False,export_lights=False,export_animations=False,
                              export_yup=True,export_morph_normal=False,export_image_format="AUTO")
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str(opt.out/"jade.blend"),compress=True)
    if opt.review:
        opt.review.mkdir(parents=True,exist_ok=True)
        for name,angle,full in [("face",0,False),("quart-gauche",-35,False),
                                 ("quart-droit",35,False),("en-pied",0,True),("profil",90,False),("dos",180,True)]:
            camera(scene,angle,full)
            scene.render.filepath=str(opt.review/(name+".png"))
            bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    main()
