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
from turnaround import DEPTH_SCALE, drawing_row, section, axis
from motion_rig import fit_open_lips, register_face, register_hair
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


def crown_fit_x(x, row):
    """Keep the attachment fixed and bring both outer silhouettes in 5.1 cm."""
    relative = x - 1920
    outside_temple = ease_between(abs(relative), 296, 465)
    cranial_band = ease_between(row, 412, 554) * (1 - ease_between(row, 925, 1135))
    # The outermost fibres receive the full sweep. The reported width is
    # the median at 10–18 % of standing height and includes the attachments.
    per_side = 0.0256 / UNIT
    return x - math.copysign(per_side * outside_temple * cranial_band, relative)


def uv(name, x, row):
    p = PART[name]
    ax, ay, width, height = p["atlas"]
    cx, cy = p["crop"][:2]
    scale = DATA["artScale"]
    size = DATA["atlasSize"]
    u = min(width - .5, max(.5, (x - cx) * scale))
    v = min(height - .5, max(.5, (row - cy) * scale))
    return ((ax + u) / size, 1 - (ay + v) / size)


def column(name, y, i):
    section = np.array(PART[name]["sections"])
    return float(np.interp(y, section[:, 0], section[:, i]))


def cranium(x, row):
    # A flatter facial plane carries Jade's drawn eyes; cheek curvature rises
    # towards the temples. A small Gaussian offset builds the nasal tip.
    left, right = column("head", row, 1), column("head", row, 2)
    mid = (right + left) * .5
    rx = max(1.0, (right - left) * .5)
    t = min(1.0, abs(x - mid) / rx)
    front,rear,_,_=section("head",drawing_row(row))
    radius=(rear-front)/2
    depth=(373 - (front+rear)/2 + radius*math.sqrt(max(0,1-t*t)))*DEPTH_SCALE
    return depth + 3 * math.exp(-((x - 1921)/24)**2 - ((row - 855)/33)**2)


def weight_pair(row, center, span, top, bottom):
    t = max(0, min(1, (row - center + span) / (2 * span)))
    return {top: 1 - t, bottom: t}


def weights(part, row):
    side = part[-2:]
    if part.startswith("upperArm"):
        if row < 1720:
            return weight_pair(row, 1560, 120, "chest", "upperArm" + side)
        if row < 2440:
            return weight_pair(row, 2170, 125, "upperArm" + side, "lowerArm" + side)
        return weight_pair(row, 2660, 80, "lowerArm" + side, "hand" + side)
    if part.startswith("upperLeg"):
        if row < 4120:
            return weight_pair(row, 3550, 185, "upperLeg" + side, "lowerLeg" + side)
        return weight_pair(row, 4430, 115, "lowerLeg" + side, "foot" + side)
    if part == "torso":
        return weight_pair(row, 1640, 290, "chest", "spine")
    if part == "neck":
        return weight_pair(row, 1120, 125, "neck", "chest")
    if part == "skirt":
        return weight_pair(row, 2080, 160, "hips", "skirt")
    if part == "fringe" or part == "hairBack" or part in ("head", "mouth") or part.startswith("lid."):
        return {"head": 1}
    if part.startswith(("ear.", "hair.")):
        pivot = 590 if part.startswith("ear.") else 830
        return weight_pair(row, pivot, 90, "head", part)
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
        bone("upperArm" + side, point(385,1335), point(515,2170), "chest")
        bone("lowerArm" + side, point(515,2170), point(615,2650), "upperArm" + side)
        bone("hand" + side, point(615,2650), point(655,2840,10), "lowerArm" + side)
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

    def vertex(self, x, y, depth, pigment=(1,1,1)):
        self.points.append(xyz(x,y,depth))
        self.uv.append(uv(self.part, x, y))
        self.pigment.append(pigment)
        self.weights.append(weights(self.part, y))
        return len(self.points) - 1

    def face(self, poly, material=0, corner_uv=None):
        self.face_uv.append(corner_uv)
        self.faces.append(poly)
        self.material.append(material)

    def mesh(self, rig, mats):
        mesh = bpy.data.meshes.new("Jade | " + self.part)
        mesh.from_pydata(self.points, [], self.faces)
        mesh.update()
        ob = bpy.data.objects.new(self.part + " | paint", mesh)
        bpy.context.collection.objects.link(ob)
        for mat in mats:
            mesh.materials.append(mat)
        mesh.uv_layers.new(name="Drawing coordinates")
        colors = mesh.color_attributes.new(name="Pigment", type="BYTE_COLOR", domain="CORNER")
        tex_uv = mesh.uv_layers['Drawing coordinates']
        for face, mat, corner_uv in zip(mesh.polygons, self.material, self.face_uv):
            face.material_index = mat
            face.use_smooth = True
            for corner,idx in enumerate(face.loop_indices):
                vi = mesh.loops[idx].vertex_index
                tex_uv.data[idx].uv = corner_uv[corner] if corner_uv else self.uv[vi]
                colors.data[idx].color_srgb = (*self.pigment[vi], 1) if mat == 1 else (1,1,1,1)
        groups = {}
        for vi, assignments in enumerate(self.weights):
            for name, weight in assignments.items():
                if weight <= 0:
                    continue
                if name not in groups:
                    groups[name] = ob.vertex_groups.new(name=name)
                groups[name].add([vi], weight, "REPLACE")
        ob.parent = rig
        mod = ob.modifiers.new("Jade rig", "ARMATURE")
        mod.object = rig
        return ob


def turn_uv(part, longitude, row):
    x,y,w,h,top,bottom=TURN["rings"][part]
    aw,ah=TURN["size"]
    v=float(np.clip((row-top)/(bottom-top),0,1))
    return ((x+.5+longitude*(w-1))/aw,1-(y+.5+v*(h-1))/ah)


def nape_uv(sign, x, y, depth):
    # Positional registration makes the paint agree where two separately
    # skinned locks overlap. Both sides use their own half of the back study.
    across=(99-depth+.15*(abs(x-1920)-287))/378
    u=.5+sign*(.025+.456*max(0,min(1,across)))
    return turn_uv("nape",u,y)


def depth_at(part, x, y, a, rx, mid):
    c = math.cos(a)
    if part == "head":
        if c>=0:
            return cranium(x,y)
        front,rear,_,_=section("head",drawing_row(y))
        return (373-(front+rear)/2+(rear-front)*c/2)*DEPTH_SCALE
    if part == "neck":
        anterior=float(np.interp(y,[907,990,1070,1165,1348],[87,156,163,126,104]))
        posterior=float(np.interp(y,[907,990,1070,1165,1348],[-60,-63,-71,-93,-118]))
        return (anterior+posterior)*.5+(anterior-posterior)*c*.5
    family="arm" if "Arm" in part else "leg" if "Leg" in part else part
    sy=drawing_row(y)
    front,rear,_,_=section(family,sy)
    # The measured silhouette shapes the bust, glutes, calf and heel.
    center=(front+rear)/2
    radius=(rear-front)/2
    depth = (axis(sy)-center+radius*c)*DEPTH_SCALE
    if part == "skirt":
        # 14.5 mm on each sagittal extremity in the measured skirt band.
        # Blend out towards the waist, retaining its original stitched seam.
        depth += c * (0.0145 / UNIT) * ease_between(y, 1985, 2450)
    return depth

def body_surface(part, rig, mats):
    # Cross sections form a closed shell. The painted front uses the same
    # X/Z projection as the mobile drawing. The opposite hemisphere has a
    # purpose-built colour field, avoiding a second face or a second bow.
    data = PART[part]["sections"]
    # Decimate long straight sections, retaining the extremities.
    step = 2 if part in ("head", "fringe") or part.startswith(("ear.", "hair.")) else 3
    sections = data[::step]
    if sections[-1][0] != data[-1][0]:
        sections = sections + [data[-1]]
    s = Surface(part)
    count = 64 if part in ("head", "fringe") else 40
    for row, left, right, r,g,b in sections:
        rx = max(.5, (right-left)*.5)
        mid = (left+right)*.5
        for j in range(count):
            angle = TAU*j/count
            x = mid + rx*math.sin(angle)
            d = depth_at(part, x, row, angle, rx, mid)
            shade = .91 + .045*math.sin(angle)
            if part.startswith("hair") or part == "fringe":
                shade += .035*math.cos(17*angle + .002*row)
            tint = np.array([r,g,b], dtype=float)
            if part == "head":
                tint = np.array([250,213,192])
            if part in ("torso","skirt"):
                pleat=math.cos(14*angle + .0007*row)
                tint = np.array([157,191,169])*(1+.068*pleat)
                if part=="skirt" and row<1930:
                    tint *= .82
            vi=s.vertex(x,row,d,tuple(np.clip(tint*shade/255,0,1)))
            if part == "neck":
                # The extreme edge of the old neck layer contains an
                # alignment outline, visible in profile as a serrated stripe.
                # Continue the clean central skin pigment over the curved side.
                s.uv[vi]=uv(part,mid+(x-mid)*.70,row)
    for i in range(len(sections)-1):
        for j in range(count):
            k = (j+1)%count
            back = int(math.cos(TAU*(j+.5)/count)<0)
            ids=(i*count+j,(i+1)*count+j,(i+1)*count+k,i*count+k)
            # One drawn iris and mouth per side. The entire anterior cheek
            # shares the native UV drawing, which curves round to profile.
            # The posterior cheek receives skin from the turnaround.
            boundary=0 if part=="head" else .77
            if part in TURN["rings"] and math.cos(TAU*(j+.5)/count)<boundary:
                u,v=j/count,(j+1)/count
                a,b=sections[i][0],sections[i+1][0]
                s.face(ids,2,[turn_uv(part,u,a),turn_uv(part,u,b),turn_uv(part,v,b),turn_uv(part,v,a)])
            elif part == "neck":
                s.face(ids,0)
            else:
                s.face(ids,back)
    # Triangle fans leave no open neck, wrist, hem or sole in the geometric shell.
    for i in [0,len(sections)-1]:
        ids = range(count) if i == 0 else reversed(range(count))
        s.face(tuple(i*count+j for j in ids), 1)
    return s.mesh(rig,mats)


def cut_shell(part, rig, mats, pixels):
    # Clip each lattice triangle at the alpha contour. Both the front and
    # the return follow each painted lock, including gaps between strands.
    # An extrusion of a whole horizontal span would bridge these empty gaps.
    ax,ay,w,h = PART[part]["atlas"]
    rgba = pixels[::-1][ay:ay+h,ax:ax+w]
    cx,cy = PART[part]["crop"][:2]
    alpha = rgba[:,:,3].copy()
    if part == "hairBack":
        # The original Live2D underpaint has two square roots and a flat
        # lower edge. Keep its painted outer tufts on the rounded 3D nape.
        xx = np.abs(cx + (np.arange(w) + .5) / DATA["artScale"] - 1920)
        yy = cy + (np.arange(h) + .5) / DATA["artScale"]
        inner = np.interp(yy, [408, 665, 835, 1070, 1300, 1550, 1700, 1790],
                         [305, 298, 307, 319, 314, 336, 381, 499])
        alpha *= np.clip((xx[None,:] - inner[:,None]) / 13, 0, 1)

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
    stride = 6 if part=="hairBack" else 5
    cols = list(range(0,w-1,stride))+[w-1]
    rows = list(range(0,h-1,stride))+[h-1]
    coords = [(px,py,float(alpha[py,px])) for py in rows for px in cols]
    s = Surface(part)
    surf_indices = {}
    borders = {}
    reverse_uv = {}
    thickness = {"hairBack":45,"fringe":28}.get(part,25)

    def index(px,py):
        key = round(px*128),round(py*128)
        if key in surf_indices:
            return surf_indices[key]
        x,y = cx+(px+.5)/DATA["artScale"],cy+(py+.5)/DATA["artScale"]
        t = min(1,abs((x-1920)/405))
        if part=="fringe":
            # A single curved photographic projection spans the bangs and
            # temples. The ahoge departs from and returns to the scalp.
            d = float(np.interp(y,[88,240,350,490,700,900],[0,20,185,253,280,245]))
            d = d*math.sqrt(1-t*t) - 140*t*t
            d -= 105*min(1,max(0,(y-670)/170))*max(.15,t)
            if 582<=y<=908:
                left,right=column("head",y,1),column("head",y,2)
                outside=max(0,left-x,x-right)
                fade=max(0,1-outside/110)*min(1,(y-582)/44)
                d += max(0,cranium(x,y)+7-d)*fade
            if y<265:
                d=float(np.interp(y,[88,120,165,204,238,265],[115,8,-91,-101,-46,17]))
        elif part=="hairBack":
            # The rear tuft drawing is backed by the modelled nape. Keep
            # its masked interior well behind the neck and mobile sleeves.
            sy=min(355,drawing_row(y))
            anterior,posterior,_,_=section("scalp",sy)
            rel=min(1,abs((x-1920)/700))
            sx=float(np.interp(rel,[0,.3,.63,1],[anterior+12,anterior+20,
                                (anterior+posterior)*.5,posterior-5]))
            d=(axis(sy)-sx)*DEPTH_SCALE
        elif part.startswith("ear."):
            d = float(np.interp(abs(x-1920),[280,375,500,630],[0,-60,-172,-320]))
        else:
            base=float(np.interp(y,[775,960,1140,1334],[48,55,96,137]))
            root_inset=54*(1-ease_between(y,791,900))
            d=base+.64*(300-abs(x-1920))-root_inset
        # Give each side strip its own opaque pigment from the nearest
        # interior pixels. Edge UVs would alternate between alpha and paint.
        ix,iy=round(px),round(py)
        sample=rgba[max(0,iy-3):iy+4,max(0,ix-3):ix+4]
        solid=sample[sample[:,:,3]>.75,:3]
        if len(solid):
            rgb=np.median(solid,axis=0)
            tint=np.where(rgb<=.0031308,12.92*rgb,1.055*np.maximum(rgb,0)**(1/2.4)-.055)
        else:
            tint=np.array([.35,.49,.28])
        front = s.vertex(x,y,d,tuple(np.clip(tint*.94,0,1)))
        center_x=(PART[part]["crop"][0]+PART[part]["crop"][2])*.5
        taper=.65+.35*math.sin(math.pi*min(1,max(0,py/max(1,h-1))))
        edge = ease_between(float(distance[iy,ix]), 0, 14)
        wall = (2.5 + (thickness-2.5)*edge) * taper
        painted_x = crown_fit_x(x,y) if part == "hairBack" or part.startswith("ear.") else x
        s.points[front] = xyz(painted_x,y,d)
        inner_x = painted_x + .018*edge*(center_x-x)
        back = s.vertex(x,y,d-wall,tuple(np.clip(tint*.85,0,1)))
        s.points[back] = xyz(inner_x,y,d-wall)
        if part == "hairBack":
            # Use the rear painting over the returning surfaces. Depth at
            # the roots remains continuous with the existing scalp shell.
            longitudinal = .5 - math.asin(np.clip((x-1920)/720,-1,1))/TAU
            paint_row = float(np.interp(y,[408,850,1130,1490,1790],[430,805,1040,1300,1510]))
            reverse_uv[back] = turn_uv("scalp",longitudinal,paint_row)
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
        if len(set(poly))<3:
            return
        s.face(tuple(poly))
        back = tuple(v+1 for v in reversed(poly))
        if part == "hairBack":
            s.face(back,2,[reverse_uv[v] for v in back])
        else:
            s.face(back)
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
        s.face((a,b,b+1,a+1),1)
    return s.mesh(rig,mats)


def study_cranium(rig,mats):
    # The envelope uses the actual sagittal outline of the design, including
    # the projection of the nose, lips and chin, and the back of the skull.
    levels,count=130,112
    first,last=265,1607
    radii=[(265,12),(320,148),(500,290),(700,304),(860,305),(1050,310),
           (1320,393),(1420,420),(1490,366),(1550,241),(1607,9)]
    shape=Surface("hairBack")
    levels_y=np.linspace(first,last,levels)
    for i,y in enumerate(levels_y):
        sy=drawing_row(y)
        front,rear,_,_=section("scalp",sy)
        center=(front+rear)/2
        sagittal=(rear-front)/2
        rx=float(np.interp(y,*np.transpose(radii)))
        for j in range(count):
            angle=TAU*j/count
            c=math.cos(angle)
            x=1920+rx*math.sin(angle)
            sx=center-sagittal*c
            d=(axis(sy)-sx)*DEPTH_SCALE
            if c>.45 and 627<=y<1032:
                left,right=column("head",y,1),column("head",y,2)
                if left<=x<=right:
                    d=min(d,cranium(x,y)-5)
            if c>.30 and y>1025:
                d=min(d,-30)
            shape.vertex(x,y,d)
    for i in range(levels-1):
        for j in range(count):
            k=(j+1)%count
            a,b=levels_y[i],levels_y[i+1]
            u,v=j/count,(j+1)/count
            shape.face((i*count+j,(i+1)*count+j,(i+1)*count+k,i*count+k),2,
                       [turn_uv("scalp",u,a),turn_uv("scalp",u,b),
                        turn_uv("scalp",v,b),turn_uv("scalp",v,a)])
    shape.face(tuple(range(count)),1)
    shape.face(tuple(reversed(range((levels-1)*count,levels*count))),1)
    ob=shape.mesh(rig,mats)
    ob.name="Crâne et nuque | étude multivue"

def ear_roots(rig,mats):
    # A continuous temporal lock overlaps the fringe in front and the nape
    # behind. Its front rim recedes under the mobile ear towards the tip.
    guide=np.array([(448,249,2,-93,6),(523,269,29,-67,81),
                    (608,287,54,-58,144),(702,301,59,-45,162),
                    (799,313,57,-42,155),(898,291,44,-59,116),
                    (982,269,14,-85,56),(1015,259,2,-88,7)])
    for sign,side in [(1,"L"),(-1,"R")]:
        surf=Surface("hairBack")
        rows,n=36,36
        heights=np.linspace(448,1015,rows)
        paint={}
        for i,y in enumerate(heights):
            center,rx,depth,rd=(float(np.interp(y,guide[:,0],guide[:,k])) for k in (1,2,3,4))
            for j in range(n):
                a=TAU*j/n
                x=crown_fit_x(1920+sign*(center-12)+rx*math.sin(a),y)
                d=depth+rd*math.cos(a)-1.2*max(0,abs(x-1920)-297)
                vi=surf.vertex(x,y,d,(.29,.43,.27))
                paint[vi]=nape_uv(sign,x,y,d)
        for i in range(rows-1):
            for j in range(n):
                a=i*n+j
                b=i*n+(j+1)%n
                ids=(a,a+n,b+n,b)
                surf.face(ids,2,[paint[v] for v in ids])
        surf.face(tuple(range(n)),1)
        surf.face(tuple(reversed(range((rows-1)*n,rows*n))),1)
        ob=surf.mesh(rig,mats)
        ob.name="Sous-peinture de tempe."+side


def nape_locks(rig,mats):
    """Round the side of the hair continuously from ear to shoulder."""
    guide=np.array([(785,237,9,-90,12),(841,252,31,-58,105),
                    (947,255,37,-53,160),(1065,269,41,-60,178),
                    (1195,276,43,-83,168),(1322,276,39,-115,122),
                    (1450,265,14,-154,40),(1520,254,2,-160,4)])
    for sign,side in [(1,"L"),(-1,"R")]:
        for strand in range(2):
            surf=Surface("hairBack")
            paint={}
            count,levels=36,46
            for i,y in enumerate(np.linspace(785,1520,levels)):
                mid,rx,depth,rd=(float(np.interp(y,guide[:,0],guide[:,k])) for k in (1,2,3,4))
                t=i/(levels-1)
                if strand:
                    mid+=39
                    rx*=.69
                    depth-=79
                    rd*=.87
                ydraw=y-42*strand*t
                for j in range(count):
                    a=TAU*j/count
                    ridge=(.5+.5*math.cos(3*a+1.6*t))**4
                    glint=(.5+.5*math.cos(8*a+1.3*t))**8
                    tint=(np.array([49,86,63])+np.array([48,54,24])*ridge+
                          np.array([14,18,8])*glint)/255
                    x=1920+sign*mid+rx*math.sin(a)
                    d=depth+rd*math.cos(a)
                    vi=surf.vertex(x,ydraw,d,tuple(tint))
                    paint[vi]=nape_uv(sign,x,ydraw,d)
            for i in range(levels-1):
                for j in range(count):
                    k=(j+1)%count
                    ids=(i*count+j,(i+1)*count+j,(i+1)*count+k,i*count+k)
                    surf.face(ids,2,[paint[v] for v in ids])
            surf.face(tuple(range(count)),1)
            surf.face(tuple(reversed(range((levels-1)*count,levels*count))),1)
            ob=surf.mesh(rig,mats)
            ob.name=f"Mèche de nuque {strand+1}.{side}"


def face_detail(part, rig, mats):
    x0,y0,x1,y1 = PART[part]["crop"]
    surface = Surface(part)
    morph = part.startswith("lid.") or part == "mouth"
    nx,ny = (20,16) if morph else (16,8)
    deployed = []
    for i in range(ny+1):
        row = y0 + i/ny*(y1-y0)
        for j in range(nx+1):
            x = x0 + j/nx*(x1-x0)
            at = row
            if morph:
                at = y0 if part != "mouth" else 932
            d = cranium(x,at) + (4 if morph else 5)
            idx = surface.vertex(x,at,d)
            surface.uv[idx] = uv(part,x,row)
            deployed.append(xyz(x,row,cranium(x,row)+4))
    for i in range(ny):
        for j in range(nx):
            v = i*(nx+1)+j
            surface.face((v,v+nx+1,v+nx+2,v+1))
    ob = surface.mesh(rig,mats)
    if morph:
        ob.shape_key_add(name="Basis")
        target = {"lid.L":"blinkLeft","lid.R":"blinkRight","mouth":"mouthOpen"}[part]
        key = ob.shape_key_add(name=target)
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
    for part in PART:
        print('Building', part, flush=True)
        if part.startswith(("lid.","brow.")) or part == "mouth":
            detail = face_detail(part,rig,mats)
            if part == "mouth":
                fit_open_lips(detail, cranium, xyz, UNIT, FLOOR)
        elif part.startswith(('ear.','hair.')) or part in ('fringe','hairBack'):
            cut_shell(part,rig,mats,pixels)
        else:
            body_surface(part,rig,mats)
    register_face(rig, mats, Surface, cranium, xyz)
    for hair, controls in (
        ("fringe", ("hairCenterLeft", "hairCenterRight", "hairAhoge")),
        ("hairBack", ("hairBackTips",)),
    ):
        register_hair(bpy.data.objects[hair + " | paint"], UNIT, FLOOR, controls)
    study_cranium(rig,mats)
    ear_roots(rig,mats)
    nape_locks(rig,mats)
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
