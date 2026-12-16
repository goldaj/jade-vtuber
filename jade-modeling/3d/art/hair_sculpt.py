"""Closed hair masses and swept ears in Jade's registered drawing coordinates."""
import math

import numpy as np
import lock_sweep
from lock_sweep import sweep
from hair_mantle import mantle

TAU = math.tau


def brush_material(materials):
    brush = materials[2].copy()
    brush.name = "Jade | mèches et pavillons"
    return (*materials, brush)


# The skull has one round envelope. The smaller radius represents the hairline
# seen from the front, the sagittal radius follows the independent side study.
CAP = np.array([
    (234,   2,-80,  2), (239, 45,-80, 45),(251, 99,-81, 87),
    (270, 153,-84,128), (310,223,-86,187),(375,310,-91,254),
    (445,361,-97,314),(525,388,-108,356),(625,390,-121,378),
    (730,376,-134,385),(870,353,-145,378),(1000,329,-156,343),
    (1110,286,-173,295),(1200,226,-183,228),(1280,133,-191,134),
    (1310,3,-191,3)],dtype=float)


def fit_crown(points, unit, floor):
    # Narrow the crown only *above* the temples. The sagittal curve and the
    # height of the animated curl stay fixed. The same deformation is applied
    # to the cap, the laid-in roots and all overlapping locks after UV fitting.
    p = np.asarray(points)
    row = floor - p[:,2]/unit
    t = np.clip((row-162)/87, 0, 1)
    amount = np.exp(-((row-251)/124)**2)*t*t*(3-2*t)
    p[:,0] *= 1 - .225*amount
    p[:,2] -= 8*unit*amount
    return p.tolist()


def cap_radius(y):
    return [float(np.interp(y,CAP[:,0],CAP[:,i])) for i in (1,2,3)]


def fringe_depth(x,y,face_depth):
    rx,mid,depth=cap_radius(y)
    rel=abs(x-1920)/max(1.,rx)
    # A full sagittal forehead and distinct, gently raised bang ridges.
    cosine=math.sqrt(max(.004,1-min(.998,rel)**2))
    wave=5*math.cos((x-1920)*.021 + y*.002)
    join = float(np.clip((y-242)/39,0,1))
    join *= join*(3-2*join)
    result=mid + depth*cosine + (6+wave)*join - 12*(1-join)
    if y>529:
        # Keep the far edge of the lock behind the eye while the inside edge
        # strokes the cheek. The broad tip curls forward around the cheekbone.
        taper=np.clip((y-569)/132,0,1)
        taper=taper*taper*(3-2*taper)
        tip=max(0,1-abs(abs(x-1920)-240)/117)
        result+=taper*(22*tip-17*min(rel,1))
        if abs(x-1920)<284:
            result=max(result,face_depth(x,y)+7)
        eye_band = np.clip((y-605)/151,0,1)
        eye_band = eye_band**2*(1.55-.55*eye_band)
        aperture=39-.61*(abs(x-1920)-215)
        temple=np.clip((abs(x-1920)-145)/74,0,1)
        result-=eye_band*temple**2*(3-2*temple)*max(0,result-aperture)
        # Keep the separate ends of the fringe close to the forehead in profile.
        center = 1 - np.clip((abs(x-1920)-58)/98,0,1)
        center = center*center*(3-2*center)
        drop = np.clip((y-529)/221,0,1)
        result -= (31*center + 19)*drop**2*(3-2*drop)
    return float(result)


def add_curl(surface, atlas):
    # The green base emerges from the visible part, with a luminous swept arc.
    # Bend the return out of the plane of the stem so the tip clears
    # the upper arc when the neck turns into the left three-quarter pose.
    path = [(1,336,101,3,5), (9,311,108,8,11), (34,265,50,16,19),
            (51,216,-7,26,29), (45,178,-49,28,29), (21,140,-68,22,25),
            (-12,114,-60,15,19), (-51,100,-36,10,14), (-98,106,11,6,8), (-139,129,79,.4,.5)]
    rows = sweep(surface, atlas, "sprout", path, steps=48, sides=18, roll=-13)
    # Keep Jade 1.30 m high without scaling her rig or shifting the root.
    ids = [vi for ring in rows for vi in ring]
    root_z = sum(surface.points[v][2] for v in rows[0])/len(rows[0])
    highest = max(surface.points[v][2] for v in ids)
    factor = (1.30-root_z)/(highest-root_z)
    for vi in ids:
        x,d,z = surface.points[vi]
        surface.points[vi] = (x,d,root_z+(z-root_z)*factor)


def crown(surface_class,rig,mats):
    surface=surface_class("hairBack")
    n,levels=68,35
    rows=[]; data={}
    for f in np.linspace(0,1,levels):
        ring=[]
        for j in range(n):
            angle=TAU*j/n
            cosine=math.cos(angle)
            # The cap ends under the real fringe. Below the ear the painterly
            # clumps form the silhouette while the nape is a separate core.
            end=np.interp(cosine,[-1,-.38,0,.26,.65,1],[1285,1260,1000,856,618,598])
            y=234+(end-234)*f**1.55
            rx,mid,rd=cap_radius(y)
            x=1920+rx*math.sin(angle)
            d=mid+rd*cosine
            inset=np.clip((y-345)/160,0,1)*np.clip((1-abs(cosine-.30)/.67),0,1)
            x=1920+(x-1920)*(1-.105*inset)
            d-=22*inset
            # Make room for the backing and the lower fringe. The canopy
            # must never become the frontmost layer at the hairline.
            lower = np.clip((y-404)/157,0,1)
            near = np.clip((cosine-.67)/.23,0,1)
            d -= 48*lower*lower*(3-2*lower)*near*near*(3-2*near)
            vi=surface.vertex(x,y,d)
            data[vi]=(j/n,y)
            ring.append(vi)
        rows.append(ring)
    # Turn the rim inward above the eyes. The old flat fan extended down
    # over the eyebrows and exposed a constant-colour triangle at the temple.
    # These return rings carry the same registered painting as the outside.
    from hair_projection import crown_paint, FLOOR, UNIT
    rim = np.array([surface.points[v] for v in rows[-1]])
    rim = np.column_stack((1920+rim[:,0]/UNIT,FLOOR-rim[:,2]/UNIT,-rim[:,1]/UNIT))
    center_point = np.array((1920,565,-142))
    for f in (.18,.39,.63,.82,.97):
        ring=[]
        for j,point in enumerate(rim):
            x,y,d = point*(1-f)+center_point*f
            y -= 26*math.sin(math.pi*f)
            vertex = surface.vertex(x,y,d)
            data[vertex] = (j/n,y)
            ring.append(vertex)
        rows.append(ring)
    cap_mats = crown_paint(surface,rows,mats,data)
    surface.face(rows[0][::-1],1)
    surface.face(rows[-1],1)
    ob=surface.mesh(rig,cap_mats)
    ob.name="Calotte | ligne de naissance"


def temple_bangs(surface, sign, atlas):
    # Two distinct curved planes meet underneath the brow. The lamp-green
    # edge hooks under the cheek, one fine lock crosses it above the tip.
    # The band above the ear connects the temple stroke to the darker back.
    crest = [
        (24,266,-76,6,6), (137,290,-99,35,38),(221,350,-118,69,41),
        (287,444,-131,73,43),(344,570,-125,83,39),(349,678,-120,68,31),
        (317,734,-119,38,26),(282,763,-137,19,15),(247,772,-169,.5,.5)]
    sweep(surface,atlas,"laurel",crest,sign=sign,azimuth=83,roll=24,steps=42,sides=18)
    # A thin lock passes over the ear root and the attachment of the
    # white-tipped lengths. Its arc is most visible in strict profile.
    edge = [
        (153,334,-92,7,8),(265,410,-99,32,28),(317,518,-100,55,33),
        (341,624,-84,51,29),(351,719,-61,44,22),(331,791,-27,33,19),
        (280,848,38,23,17),(242,859,65,13,16),(219,882,84,.6,.4)]
    sweep(surface,atlas,"edge",edge,sign=sign,azimuth=83,roll=-27,steps=34,sides=14)
    temple = [
        (64,275,-53,12,10), (154,327,-35,42,49), (244,401,-38,75,69),
        (304,513,-62,74,95), (316,633,-74,69,92), (304,729,-58,61,82),
        (280,794,-1,50,59), (242,842,61,29,25), (189,868,107,.55,.5)]
    sweep(surface,atlas,"temple",temple,sign=sign,azimuth=36,roll=17,steps=44,sides=20)
    cheek = [
        (34,278,12,8,7), (141,319,35,39,39), (225,394,59,61,64),
        (267,491,97,76,90), (280,589,84,83,87), (287,689,55,74,70),
        (280,765,58,62,60), (243,815,76,46,46), (193,850,113,28,30),
        (132,870,151,.55,.5)]
    sweep(surface,atlas,"cheek",cheek,sign=sign,azimuth=32,roll=-27,steps=55,sides=22,
          mural=atlas.drawing("fringe",.90))
    flick = [(257,578,61,6,8), (262,675,42,21,24), (254,764,41,23,24),
             (223,811,103,16,19), (158,844,144,.4,.4)]
    sweep(surface,atlas,"sap",flick,sign=sign,azimuth=24,roll=-7,steps=26,sides=12,
          mural=atlas.drawing("fringe",.76))


def ear(part,surface_class,rig,mats,atlas):
    sign = 1 if part.endswith(".L") else -1
    surface = surface_class(part)
    lock_sweep.ear(surface,part,atlas,sign)
    # A thin swept crest continues the cool upper arc of the ear all
    # the way up the temple. The lower half follows the turning pinna.
    arc = [(92,281,-125,7,10),(208,343,-142,45,33),(290,398,-151,64,32),
           (349,464,-142,68,31),(400,508,-124,55,23),(440,539,-122,43,16),
           (488,569,-143,31,11),(546,594,-191,18,8),(598,608,-256,.4,.4)]
    row_ids = sweep(surface,atlas,"wing",arc,sign=sign,azimuth=88,roll=5,steps=34,sides=16)
    for i,ring in enumerate(row_ids):
        w = min(1.,max(0.,(i/34-.27)/.33))
        for vi in ring:
            surface.weights[vi] = {"head":1-w,part:w}
    under = [(308,535,-118,15,12),(342,615,-81,51,48),(392,726,-87,52,53),
             (421,779,-143,42,45),(452,810,-221,23,24),(507,827,-285,.6,.7)]
    first = len(surface.points)
    sweep(surface,atlas,"earlet",under,sign=sign,azimuth=42,steps=26,sides=16)
    feather = [(332,641,-79,10,9),(367,710,-70,24,28),(397,763,-80,22,22),
               (425,802,-112,12,16),(458,832,-174,.4,.4)]
    sweep(surface,atlas,"earlet",feather,sign=sign,azimuth=44,steps=23,sides=12)
    for i in range(first,len(surface.points)):
        surface.weights[i] = {"head":.77,part:.23}
    return surface.mesh(rig,mats)


def drape_over_shoulders(surface, *, rear=False):
    """Turn the underside around the collar, preserving the painted front contour.

    Two continuous envelopes follow the bodice and the round of the sleeve.
    Ease in above the seam. A positive residual slope keeps the underside
    distinct from the outline, even where a broad lock wraps the shoulder.
    """
    from hair_projection import FLOOR, UNIT

    def ease(t):
        t = np.clip(t, 0, 1)
        return t*t*(3-2*t)

    points = np.asarray(surface.points, dtype=float)
    x = abs(points[:,0] / UNIT)
    row = FLOOR - points[:,2]/UNIT
    depth = -points[:,1]/UNIT
    residual = .122
    if rear:
        depth *= -1
        back = 256 - .00102 * np.maximum(1395 - row, 0)**2 - .00047*x**2
        sleeve = 207 + .386 * (row - 1300) - .0014 * (x-405)**2
        boundary = 8 * np.logaddexp(back/8, sleeve/8)
        gain = ease((row - 1018)/135) * ease((535-x)/107)
        pad = 27 + 16 * np.exp(-((row - 1145)/105)**2 - (x/180)**2)
    else:
        # Keep a triangle of neck visible below the jaw in profile.
        depth -= 132 * np.exp(-((row - 1000)/159)**2)
        depth += 19 * np.exp(-((row - 1175)/102)**2)
        # A soft belly just below the neck. The longest white locks round
        # forward across the shoulder before they taper at the collar.
        body = np.exp(-((row - 1148)/106)**2)
        depth += 36 * body * ease((depth+74)/156)
        # Wrap around the top seam as well as over the front. Flattening
        # only in depth would leave a hole right next to the neck.
        wrap = ease((46 - depth + .25*(row-1160))/130)
        row -= .90 * wrap * 17 * np.logaddexp(0, (row-1108)/17)
        points[:,2] = (FLOOR-row)*UNIT
        boundary = 66 + .588 * (row - 1180) - (.00049+.000001*(row-1180))*x**2
        outside = ease((x-238)/64)
        boundary -= 20 * outside * np.exp(-((row - 1147)/33)**2)
        gain = ease((row - 1095)/67)
        residual += .18 * np.exp(-((row - 1164)/106)**2)
        pad = 25
    inner = boundary + pad + residual * (depth - boundary)
    depth += gain * 12 * np.logaddexp(0, (inner-depth)/12)
    points[:,1] = (1 if rear else -1)*depth*UNIT
    surface.points = points.tolist()


def side_locks(part,surface_class,rig,mats,atlas):
    sign = 1 if part.endswith(".L") else -1
    surface = surface_class(part)
    # Three nested arcs and a short fork. Their roots are stitched visually
    # underneath the ear. Their lighter tips lie across the garment.
    charm = [
        (283,739,-49,7,9), (262,828,-56,33,45), (253,962,-51,49,61),
        (251,1076,-18,59,80), (228,1176,35,67,88), (195,1250,92,60,74),
        (146,1303,145,35,37), (90,1323,176,.65,.45)]
    sweep(surface,atlas,"floss",charm,sign=sign,azimuth=18,roll=-8,steps=40,sides=18,
          mural=atlas.drawing("hair.L",.91))
    leaf = [
        (274,825,-28,11,8), (250,926,5,36,38), (241,1016,37,41,46),
        (212,1108,83,37,40), (178,1169,132,19,24), (136,1201,152,8,11),
        (90,1207,158,.5,.5)]
    sweep(surface,atlas,"leaf",leaf,sign=sign,azimuth=22,roll=-15,steps=32,sides=14,
          mural=atlas.drawing("hair.L",.65))
    whorl = [
        (262,831,-31,9,8), (252,963,2,34,37), (250,1061,59,32,31),
        (226,1159,110,27,24), (201,1205,138,20,19), (165,1239,161,.65,.5)]
    sweep(surface,atlas,"bib",whorl,sign=sign,azimuth=24,roll=-12,sides=12,steps=26)
    outer = [(252,936,-49,5,6), (276,1042,4,19,29), (285,1142,48,23,26),
             (266,1213,95,20,22), (226,1274,120,13,16), (176,1310,151,.6,.5)]
    sweep(surface,atlas,"quill",outer,sign=sign,azimuth=41,roll=-16,sides=12,steps=28)
    fine = [(253,984,35,5,6),(237,1065,93,13,13),(207,1141,135,16,14),
            (180,1203,156,11,11),(141,1257,172,.4,.4)]
    sweep(surface,atlas,"leaf",fine,sign=sign,azimuth=17,roll=21,steps=20,sides=10)
    # Three silver strokes break up the inside, tip and outer contour.
    # Their ends travel clear of the main body, even in a strict side view.
    for path,angle,twist in (
        ([(259,987,16,7,6),(234,1094,94,12,10),(198,1189,149,14,16),
          (156,1240,177,12,10),(123,1261,183,7,6),(95,1277,184,.35,.32)],26,-12),
        ([(258,936,-25,8,6),(281,1040,-10,14,13),(298,1133,18,14,13),
          (303,1191,46,9,10),(294,1236,59,6,6),(273,1269,78,.4,.4)],76,-24),
        ([(262,960,-8,6,6),(252,1094,49,11,12),(222,1208,115,21,21),
          (192,1271,153,19,17),(151,1311,167,11,11),(118,1326,178,.4,.35)],31,12)
    ):
        sweep(surface,atlas,"quill",path,sign=sign,azimuth=angle,roll=twist,sides=10,steps=24)
    # A single flyaway peels away from the temple on each side.
    path = [(269,864,-25,6,5),(274,943,-10,11,12),(283,1021,-6,9,10),
            (304,1087,11,6,7),(326,1115,32,.4,.5)]
    sweep(surface,atlas,"bib",path,sign=sign,azimuth=66,roll=30,sides=8,steps=18)
    # A shorter curl turns around the seam. It is most visible between the
    # frontal and rear three-quarter views, where the long lock goes edge-on.
    fold = [(253,899,4,8,6),(252,996,-11,28,30),(269,1081,-8,31,34),
            (284,1159,19,32,31),(279,1210,54,24,24),(260,1255,95,11,13),
            (232,1279,117,.5,.5)]
    sweep(surface,atlas,"floss",fold,sign=sign,azimuth=66,roll=-27,steps=34,sides=12)
    # A quiet, shorter fork runs outside the larger roll. Its white
    # edge ends separately in profile and alongside the cuff from the front.
    fork = [(267,951,4,5,4),(294,1047,16,11,11),(303,1124,31,16,20),
            (304,1191,62,18,24),(297,1234,79,14,15),(286,1263,93,9,10),
            (254,1294,116,.45,.37)]
    sweep(surface,atlas,"quill",fork,sign=sign,azimuth=73,roll=-15,steps=23,sides=10)
    drape_over_shoulders(surface)
    return surface.mesh(rig,mats)


def layered_hair(surface_class,rig,mats,atlas):
    surf=surface_class("hairBack")
    mantle(surf,atlas)
    drape_over_shoulders(surf, rear=True)
    # The low crescent is placed above the shoulder rather than behind
    # the sleeve. It closes the notch between the nape and the collar.
    for sign in (-1,1):
        curl = [(210,819,-206,12,10),(234,941,-189,42,52),(258,1027,-176,58,66),
                (280,1087,-172,54,57),(285,1116,-144,33,33),
                (283,1121,-96,14,12),(264,1109,-50,.6,.4)]
        sweep(surf,atlas,"dark",curl,sign=sign,azimuth=80,roll=-22,steps=31,sides=14)
    return surf.mesh(rig,mats)
