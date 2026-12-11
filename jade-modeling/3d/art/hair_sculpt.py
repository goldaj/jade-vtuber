"""Closed hair masses and swept ears in Jade's registered drawing coordinates."""
import math
from pathlib import Path

import bpy
import numpy as np
from hair_landmarks import SIDE_LOCKS, TEMPLES, spline

TAU = math.tau
HERE = Path(__file__).resolve().parent


def brush_material(materials):
    brush = materials[2].copy()
    brush.name = "Jade | mÃ¨ches et pavillons"
    image = bpy.data.images.load(str(HERE/"hair-brush.jpg"))
    image.pack()
    next(n for n in brush.node_tree.nodes if n.type == "TEX_IMAGE").image = image
    return (*materials, brush)


def brush_uv(slot, u, v):
    w, h, border = 192, 384, 3
    x = (slot%4)*(w+2*border)+border+.5+np.clip(u,0,1)*(w-1)
    y = (slot//4)*(h+2*border)+border+.5+np.clip(v,0,1)*(h-1)
    return (x/((w+2*border)*4),1-y/((h+2*border)*3))


# The skull has one round envelope. The smaller radius represents the hairline
# seen from the front, the sagittal radius follows the independent side study.
CAP = np.array([
    (234,   2,-80,  2), (239, 45,-80, 45),(251, 99,-81, 87),
    (270, 153,-84,128), (310,223,-86,187),(375,310,-91,254),
    (445,361,-97,314),(525,388,-108,356),(625,390,-121,378),
    (730,376,-134,385),(870,353,-145,378),(1000,329,-156,343),
    (1110,286,-173,295),(1200,226,-183,228),(1280,133,-191,134),
    (1310,3,-191,3)],dtype=float)


def cap_radius(y):
    return [float(np.interp(y,CAP[:,0],CAP[:,i])) for i in (1,2,3)]


def fringe_depth(x,y,face_depth):
    rx,mid,depth=cap_radius(y)
    rel=abs(x-1920)/max(1.,rx)
    # A full sagittal forehead and distinct, gently raised bang ridges.
    cosine=math.sqrt(max(.004,1-min(.998,rel)**2))
    wave=5*math.cos((x-1920)*.021 + y*.002)
    result=mid + depth*cosine + 6 + wave
    if y>590:
        # Keep the far edge of the lock behind the eye while the inside edge
        # strokes the cheek. The broad tip curls forward around the cheekbone.
        taper=np.clip((y-590)/105,0,1)
        tip=max(0,1-abs(abs(x-1920)-240)/117)
        result+=taper*(22*tip-17*min(rel,1))
        if abs(x-1920)<284:
            result=max(result,face_depth(x,y)+7)
        eye_band=np.interp(y,[630,696,737,779,813,873,910],[0,.38,1,1,.70,0,0])
        aperture=22-.48*(abs(x-1920)-215)
        temple=np.clip((abs(x-1920)-145)/74,0,1)
        result-=eye_band*temple**2*(3-2*temple)*max(0,result-aperture)
    return float(result)


def rows_mesh(surface, rows, swatches, material=3):
    """Join consecutive closed rings with explicit corner paint coordinates."""
    count=len(rows[0])
    for i in range(len(rows)-1):
        for j in range(count):
            k=(j+1)%count
            ids=(rows[i][j],rows[i+1][j],rows[i+1][k],rows[i][k])
            surface.face(ids,material,[swatches[v] for v in ids])
    for ring in (rows[0][::-1],rows[-1]):
        surface.face(ring,material,[swatches[v] for v in ring])


def wrapped_mesh(surface,rows,slot):
    """Wrap one full painted turn, including both sides of the UV seam."""
    count=len(rows[0]); end=len(rows)-1
    for i in range(end):
        for j in range(count):
            k=(j+1)%count
            ids=(rows[i][j],rows[i+1][j],rows[i+1][k],rows[i][k])
            us=(j/count,j/count,(j+1)/count,(j+1)/count)
            vs=(i/end,(i+1)/end,(i+1)/end,i/end)
            surface.face(ids,3,[brush_uv(slot,u,v) for u,v in zip(us,vs)])
    for ring,v in ((rows[0],0),(rows[-1],1)):
        indices=range(count-1,-1,-1) if v==0 else range(count)
        surface.face([ring[j] for j in indices],3,[brush_uv(slot,j/count,v) for j in indices])


def add_curl(surface):
    # The ahoge is a free-standing tapered lock, curling in depth and sideways.
    # Drawing-space control points include cross-sectional half-width and depth.
    guide=np.array([(12,298,-73,16,15),(35,250,-98,21,28),(45,204,-121,26,38),
                    (38,166,-126,24,36),(5,127,-90,21,28),(-42,102,-35,16,23),
                    (-85,95,33,8.5,13),(-116,101,48,3.8,6),(-137,112,39,.6,.7)])
    rows=[]; paint={}
    for t in np.linspace(0,1,65):
        dx,y,d,rw,rd=spline(guide,t)
        tangent=spline(guide,min(1,t+.002))[:3]-spline(guide,max(0,t-.002))[:3]
        tangent=tangent/np.linalg.norm(tangent)
        cross=np.array([tangent[1],-tangent[0],0.])
        cross/=np.linalg.norm(cross)
        deep=np.cross(tangent,cross)
        ring=[]
        for j in range(24):
            a=TAU*j/24
            sx,sy,sd=cross*rw*math.sin(a)+deep*rd*math.cos(a)
            vi=surface.vertex(1920+dx+sx,y+sy,d+sd)
            paint[vi]=brush_uv(0,.5+.48*math.sin(a),.30+.54*(1-t))
            ring.append(vi)
        rows.append(ring)
    # The armature, torso and feet already fix the reference measurement.
    # Fit just this curl to the declared 1.30 m maximum without moving its root.
    ids=[vi for ring in rows for vi in ring]
    root_z=sum(surface.points[v][2] for v in rows[0])/len(rows[0])
    highest=max(surface.points[v][2] for v in ids)
    factor=(1.30-root_z)/(highest-root_z)
    for vi in ids:
        x,d,z=surface.points[vi]
        surface.points[vi]=(x,d,root_z+(z-root_z)*factor)
    rows_mesh(surface,rows,paint)


def crown(surface_class,rig,mats,turn_uv):
    surface=surface_class("hairBack")
    n,levels=96,57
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
    cap_mats = crown_paint(surface,rows,mats,turn_uv,data)
    surface.face(rows[0][::-1],1)
    surface.face(rows[-1],1)
    ob=surface.mesh(rig,cap_mats)
    ob.name="Calotte | ligne de naissance"


def temple_bangs(surface,sign):
    rows=[]
    for t in np.linspace(0,1,69):
        y,inside,outside,depth,thick=spline(TEMPLES,t)
        ring=[]
        for j in range(40):
            a=TAU*j/40
            across=math.sin(a)
            radius=max(.5,(outside-inside)/2)
            dx=(inside+outside)/2+radius*across
            # The inner tip follows the underside of the cheek. The broad
            # temporal face is backed by a lens with a continuous jade edge.
            d=depth+thick*math.cos(a)-.30*radius*across
            vi=surface.vertex(1920+sign*dx,y,d)
            ring.append(vi)
        rows.append(ring)
    wrapped_mesh(surface,rows,10 if sign==1 else 11)


def ear(part,surface_class,rig,mats):
    sign=1 if part.endswith(".L") else -1
    # The narrow tapered rack extends outwards and backwards from the temple.
    # Upper and lower rims meet at its tip. The underside bows inwards where
    # white fur sits in the pinna, with material continuous across its return.
    guide=np.array([(266,514,651,-56,42),(300,485,681,-61,63),
                    (335,503,722,-84,74),(375,531,762,-151,75),
                    (415,558,766,-204,69),(451,584,746,-268,53),
                    (487,607,717,-333,37),(515,620,689,-394,23),
                    (541,623,664,-456,12),(564,617,618,-500,1)],float)
    surface=surface_class(part);rows=[];paint={}
    for t in np.linspace(0,1,49):
        dx,top,bottom,d,thick=spline(guide,t)
        ring=[]
        for j in range(36):
            a=TAU*j/36
            v=(1-math.cos(a))*.5
            tufts=(12*math.exp(-((t-.53)/.038)**2)+10*math.exp(-((t-.70)/.036)**2)
                   +7*math.exp(-((t-.82)/.029)**2))
            y=top*(1-v)+bottom*v+tufts*v**4+(0 if sign==1 else 11)*t
            side=math.sin(a)
            fur=math.exp(-((v-.52)/.25)**2)
            depth=d+max(0.,thick)*side*(1-.38*fur if side>0 else .78)
            # Medial bend behind the upper rim preserves the frontal ear
            # while bringing the standing rear silhouette toward the study.
            inset=23*np.clip((t-.36)/.64,0,1)*np.clip((y-540)/82,0,1)
            # Most of the excess width on the rear drawing lies halfway
            # along the pinna. Its pointed outer rim stays almost full width.
            inset+=42*math.exp(-((t-.53)/.23)**2)
            x=1920+sign*(dx-inset)
            vi=surface.vertex(x,y,depth)
            # Weight by distance along the ear, keeping its tip responsive.
            w=min(1.,max(0.,(t-.045)/.47))
            surface.weights[vi]={"head":1-w,part:w}
            paint[vi]=brush_uv(6 if sign==1 else 7,t,v)
            ring.append(vi)
        rows.append(ring)
    rows_mesh(surface,rows,paint)
    return surface.mesh(rig,mats)


def side_locks(part,surface_class,rig,mats):
    sign=1 if part.endswith(".L") else -1
    guide=SIDE_LOCKS
    surface=surface_class(part);rows=[]
    for t in np.linspace(0,1,49):
        y,dx,d,rw,rd=spline(guide,t)
        ring=[]
        for j in range(32):
            a=TAU*j/32
            side=math.sin(a); anterior=math.cos(a)
            x=1920+sign*(dx+rw*side)
            row=y-.12*rw*side*t
            vi=surface.vertex(x,row,d+rd*anterior)
            ring.append(vi)
        rows.append(ring)
    wrapped_mesh(surface,rows,8 if sign==1 else 9)
    return surface.mesh(rig,mats)


def nape_core(surf,turn_uv):
    # A continuous underlayer retains the full body of the dark hair in the
    # frontal drawing when the head turns. The individually swept ends sit
    # over it. The underside grows shorter towards the cheek and shoulders.
    guide=np.array([(450,205,-191,107),(610,283,-210,135),(797,311,-231,174),
                    (928,347,-243,202),(1063,375,-259,213),(1190,413,-273,214),
                    (1320,434,-293,200),(1413,418,-309,181),(1498,357,-317,139),
                    (1565,242,-327,88),(1595,127,-332,45),(1609,3,-336,1)])
    rows=[];props={};count=84
    for f in np.linspace(0,1,59):
        y,rx,depth,rd=spline(guide,f)
        ring=[]
        for j in range(count):
            angle=TAU*j/count
            c=math.cos(angle); side=math.sin(angle)
            row=y-f**2*(48*c+18*math.cos(7*angle))
            x=1920+rx*side
            vi=surf.vertex(x,row,depth+rd*c)
            props[vi]=(j/count,row)
            ring.append(vi)
        rows.append(ring)
    for i in range(len(rows)-1):
        for j in range(count):
            k=(j+1)%count
            ids=(rows[i][j],rows[i+1][j],rows[i+1][k],rows[i][k])
            c=math.cos(TAU*(j+.5)/count)
            if c>.12 and props[ids[0]][1]>862:
                surf.face(ids,0)
            else:
                us=[j/count,j/count,(j+1)/count,(j+1)/count]
                surf.face(ids,2,[turn_uv("scalp",u,props[vi][1]) for u,vi in zip(us,ids)])
    for ring in (rows[0][::-1],rows[-1]):
        surf.face(ring,2,[turn_uv("nape",.15,1360)]*len(ring))


# Root to tip control points for each visible tier. Columns are drawing row,
# transverse/sagittal radius, depth of the central axis, width and thickness.
# Each tier finishes *higher* at the tip, giving the flicks visible in profile.
TIERS=[
    [(303,143,148,-91,3,2),(402,289,305,-100,66,21),(555,357,367,-106,80,31),
     (712,373,394,-109,80,34),(825,380,409,-111,69,32),(871,409,440,-111,39,22),
     (863,468,483,-110,1,1)],
    [(467,234,290,-122,39,17),(627,315,351,-130,84,38),(818,354,386,-132,94,42),
     (992,371,428,-138,94,41),(1081,402,451,-134,78,35),(1122,464,484,-131,49,26),
     (1103,544,513,-129,1,1)],
    [(648,244,268,-166,39,22),(816,327,331,-176,83,37),(1000,369,372,-170,102,49),
     (1178,393,401,-175,102,46),(1260,443,430,-171,82,35),(1286,506,466,-161,46,22),
     (1263,593,508,-154,1,1)],
    [(802,221,219,-173,44,22),(1000,297,282,-180,90,35),(1171,370,347,-181,102,48),
     (1356,400,398,-174,106,47),(1428,447,419,-173,84,36),(1467,507,452,-166,47,24),
     (1440,581,482,-158,1,1)],
    [(921,171,161,-206,37,20),(1081,239,210,-213,82,37),(1250,281,262,-220,101,46),
     (1425,316,307,-210,99,44),(1517,350,333,-201,79,36),(1563,388,356,-193,48,22),
     (1552,438,378,-185,1,1)],
]


def side_fans(surf,projection):
    # The source mobile painting carries two large outward flicks behind each
    # shoulder. Trace their X/Z paths separately from the deeper nape tiers.
    # Both tips move away from the face in depth and remain in front of the
    # occipital tips when seen in profile.
    guides=(
        [(769,301,-165,20,20),(901,339,-177,59,68),(1005,372,-194,73,90),
         (1068,412,-216,82,82),(1104,472,-244,65,58),(1121,532,-271,32,33),
         (1112,584,-296,1,1)],
        [(978,306,-226,27,26),(1109,366,-249,74,78),(1231,422,-266,96,108),
         (1321,483,-291,104,101),(1377,548,-319,83,79),(1399,605,-349,48,48),
         (1370,688,-404,1,1)])
    for sign in (-1,1):
        for tier,path in enumerate(guides):
            path=np.asarray(path,dtype=float)
            rows=[];paint={}
            def trajectory(t):
                y,r,d,w,h=spline(path,t)
                # The native part is slightly asymmetric at the shoulders.
                y+=(26 if tier==0 else -35)*t*t if sign<0 else 0
                return np.array([sign*r,y,d]),w,h
            for t in np.linspace(0,1,41):
                center,width,depth=trajectory(t)
                tang=trajectory(min(1,t+.002))[0]-trajectory(max(0,t-.002))[0]
                tang/=np.linalg.norm(tang)
                # The two painted sides face the viewer obliquely: give the
                # fan a real sagittal thickness without doubling its front ink.
                normal=np.array([.25*sign,0.,.97]);normal-=tang*np.dot(normal,tang)
                normal/=np.linalg.norm(normal)
                across=np.cross(tang,normal)
                ring=[]
                for j in range(32):
                    a=TAU*j/32
                    co=center+max(1,width)*math.sin(a)*across+max(1,depth)*math.cos(a)*normal
                    vi=surf.vertex(1920+co[0],co[1],co[2])
                    paint[vi]=brush_uv(3+tier,.5+.48*math.sin(a),t)
                    ring.append(vi)
                rows.append(ring)
            projection.join(surf,rows,paint,88 if sign==1 else 272)


def occipital_tips(surf,projection):
    # Profile outlines traced at drawing rows 225, 251, 291 and 327. These
    # are staggered in X. Each one overtakes the posterior contour at a
    # different height, then exposes the underlayer beneath its tip.
    paths=(
        [(38,610,-283,27,19),(53,731,-386,73,30),(74,826,-432,98,36),
         (102,882,-480,86,33),(133,919,-528,63,29),(160,932,-557,31,15),(199,918,-597,1,1)],
        [(-45,701,-300,27,16),(-71,838,-401,80,31),(-101,937,-458,106,42),
         (-129,996,-498,88,41),(-151,1040,-548,69,34),(-185,1062,-597,43,20),(-209,1044,-664,1,1)],
        [(44,810,-301,25,17),(68,948,-390,82,32),(95,1046,-443,115,43),
         (118,1140,-474,107,48),(156,1204,-531,81,39),(195,1239,-607,44,21),(222,1218,-687,1,1)],
        [(-42,965,-303,23,17),(-62,1091,-372,78,32),(-88,1216,-427,112,43),
         (-115,1304,-474,107,46),(-151,1370,-523,83,37),(-178,1401,-587,44,19),(-209,1369,-656,1,1)])
    for index,guide in enumerate(paths):
        path=np.array(guide)
        rows=[];paint={}
        for t in np.linspace(0,1,40):
            v=spline(path,t)
            tangent=spline(path,min(1,t+.002))[:3]-spline(path,max(0,t-.002))[:3]
            tangent/=np.linalg.norm(tangent)
            span=np.array([1.,0.,0.]);span-=np.dot(span,tangent)*tangent
            span/=np.linalg.norm(span)
            normal=np.cross(span,tangent)
            ring=[]
            for j in range(28):
                a=TAU*j/28
                x,y,d=v[:3]+max(1,v[3])*math.sin(a)*span+max(1,v[4])*math.cos(a)*normal
                vi=surf.vertex(1920+x,y,d)
                paint[vi]=brush_uv(1+index,.5+.49*math.sin(a),t)
                ring.append(vi)
            rows.append(ring)
        projection.join(surf,rows,paint,157 if guide[0][0]>0 else 204)


def layered_hair(surface_class,rig,mats,turn_uv):
    from hair_projection import HairProjection
    projection=HairProjection(mats)
    surf=surface_class("hairBack")
    nape_core(surf,turn_uv)
    side_fans(surf,projection)
    occipital_tips(surf,projection)
    # Alternating partings overlap the roots, while tips terminate independently.
    azimuths=((97,156,215,265),
              (104,252),
              (89,139,220,270),
              (101,251),
              (114,192,244))
    for tier,(guide,angles) in enumerate(zip(TIERS,azimuths)):
        guide=np.array(guide,dtype=float)
        for k,phi in enumerate(angles):
            rows=[];paint={}
            turn=1 if phi<180 else -1
            variation=math.sin(k*2.7+tier*1.17)
            def path(t):
                y,radius,rad_d,mid,width,thick=spline(guide,t)
                outer=abs(math.sin(math.radians(phi)))
                relative=min(phi,360-phi)
                # The profile study has outward, posterior flicks. The side
                # locks turn progressively AWAY from the cheek; rear locks
                # fan laterally from the midline instead of circling forwards.
                sweep=3*math.sin(math.pi*t)+np.clip((140-relative)*.77,-28,36)*t**2.25
                angle=math.radians(phi+turn*sweep)
                y+=t*t*(39*(-math.cos(angle))+22*variation)
                if tier==0:
                    y+=max(0,-math.cos(angle))*t*110
                y-=t**3*(18+22*outer)
                if tier>0:
                    rad_d-=max(0,-math.cos(angle))*22*t
                # Pointed blades emerge from a broad root. Once the tangent
                # turns outward the tip is already narrow in both axes.
                taper=float(np.interp(t,[0,.36,.60,.75,.86,1],[1,1,.92,.72,.44,.28]))
                width*=taper*1.17
                thick*=taper*.81
                mid-=80*t**3*outer
                # Preserve the shorter, recessed hair between the four
                # posterior tips. The crown ahead of the ear keeps its volume.
                mid+=58*np.clip((y-770)/250,0,1)*max(0,-math.cos(angle))**2
                return np.array([radius*math.sin(angle),y,mid+rad_d*math.cos(angle)]),angle,width,thick
            for t in np.linspace(0,1,40):
                center,angle,width,thick=path(t)
                tangent=path(min(1,t+.002))[0]-path(max(0,t-.002))[0]
                tangent/=np.linalg.norm(tangent)
                span=np.array([math.cos(angle),0.,-math.sin(angle)])
                span-=tangent*np.dot(span,tangent)
                span/=np.linalg.norm(span)
                normal=np.cross(span,tangent)
                width=max(.4,width)*(1+.045*variation)
                thick=max(.4,thick)
                ring=[]
                for j in range(24):
                    a=TAU*j/24
                    across=math.sin(a)
                    radial=math.cos(a)
                    xc,y,d=center+width*across*span+thick*radial*normal
                    x=1920+xc
                    vi=surf.vertex(x,y-6*across*t,d)
                    # Follow the flow of a separate painted clump from the
                    # study. Rotate the paint with the clump, never the camera.
                    slot=(0 if tier==0 and 153<phi<204 else (1+(tier+k%2)%5))
                    paint[vi]=brush_uv(slot,.5+.49*across,t)
                    ring.append(vi)
                rows.append(ring)
            projection.join(surf,rows,paint,phi)
    return surf.mesh(rig,projection.materials())
