"""Satin pumps traced in three views, in the same mesh as each leg.

The last runs from toe to heel on one side and back on the other. The
instep is a smaller, rising aperture in that last. Separate curves for
these two boundaries keep the toe box round and the quarter close to
the ankle. The sole and heel are a continuous return underneath the foot.
"""
import math

from body_finish import mix, rgb, skin, smooth
from shoe_trim import buckle, bow


# Front depth, half-width and height of the opening. Depth and half-width
# of the matching edge of the outsole. Rows are on the r21 painting grid.
LAST = (
    (182, 0,4540, 343, 0),
    (179,20,4542, 340,26),
    (171,38,4549, 331,47),
    (155,54,4560, 316,64),
    (138,63,4566, 298,76),
    (117,67,4560, 276,84),
    ( 99,67,4547, 248,90),
    ( 81,65,4534, 219,92),
    ( 64,63,4517, 189,91),
    ( 49,61,4498, 157,86),
    ( 34,59,4482, 125,81),
    ( 18,57,4467,  92,76),
    (  1,55,4453,  61,71),
    (-15,54,4439,  26,69),
    (-33,52,4426,  -8,68),
    (-50,49,4417, -40,68),
    (-65,44,4412, -68,65),
    (-77,39,4408, -94,60),
    (-86,30,4406,-111,48),
    (-92,16,4405,-122,27),
    (-95, 0,4404,-126, 0),
)

INK = rgb(47,78,67)
MINT = rgb(161,202,178)
HIGHLIGHT = rgb(246,255,224)
SHADE = rgb(74,129,111)
EDGE = rgb(37,34,32)


def height(z):
    """Underside of the welt. Zero over the metatarsals and at the heel pad."""
    return 74*(1-smooth(z,0,193)) + 9*smooth(z,301,345)


def polish(x,z,v):
    """Paint the two toe glints, reflected light and the counter glint."""
    back = smooth(-z,65,124)
    toe = smooth(z,202,324)
    film = math.sin(math.pi*v)**.8
    paint = mix(SHADE,MINT,.45+.26*film+.25*toe)
    light = .12+.36*film + .18*back - .15*smooth(abs(x),41,76)
    paint = mix(paint,rgb(217,238,205),light)
    # Frontal broad highlight and smaller sharp reflection beneath it.
    oval = math.exp(-(((x+2)/40)**2+((v-.403)/.23)**2)**3.6)*smooth(z,163,242)
    diamond = max(0,1-abs(x)/23-abs(v-.77)/.054)**.8*toe
    # Highlights visible in profile and on the high rear seam.
    flank = math.exp(-((z-259)/39)**2-((v-.49)/.063)**2)*smooth(abs(x),44,74)
    counter = math.exp(-(x/12)**2-((v-.30)/.088)**2)*back
    paint = mix(paint,HIGHLIGHT,min(1,oval + diamond + .92*flank + counter))
    # Occlusion from the bow on the vamp, and from the raised welt.
    shadow = math.exp(-((z-187)/64)**2)*.78*(1-smooth(v,.08,.28))
    return mix(paint,INK,shadow + .30*smooth(v,.76,1))


def shoe(limb, top, shin_x, floor):
    count = len(top)
    half = count//2
    if half+1 != len(LAST):
        raise ValueError("The ankle and shoe must share their section count")
    axis = 154 if limb.sign == 1 else 194
    width = 1 if limb.sign == 1 else 1.055

    def point(u, row, z, pigment):
        # Both shoes turn very slightly inwards, as in the master drawing.
        return limb.point(axis + width*u - .101*max(0,z-18),row,z,pigment)

    def follow(ring):
        nonlocal top
        limb.join(top,ring)
        top = ring

    radial = [(math.sin(math.tau*j/count), math.cos(math.tau*j/count)) for j in range(count)]
    # Ankle bones, warm shadow, strap, rolled binding and a second shadow
    # below the band. The strap is sewn in, with no floating cylinder.
    ankle = []
    for row,radius,depth,z0 in (
        (4240,41,83,-27),(4280,44,80,-21),(4305,46,78,-17),(4323,47,77,-15),
        (4328,48,77,-15),(4330,52,81,-15),(4333,54,83,-15),(4336,55,84,-15),
        (4345,55,84,-15),(4357,55,84,-15),(4360,54,83,-15),(4363,52,81,-15),
        (4365,49,78,-15),(4371,49,78,-15),(4378,50,78,-15),
    ):
        ring = []
        ankle = []
        for j,(side,front) in enumerate(radial):
            t = smooth(row,4210,4328)
            u = (shin_x-axis)*(1-t) + radius*side
            z = z0+depth*front
            y = row + t*(77+10*front-4*side)
            paint = skin(side,front)
            if row in (4323,4328,4365,4371,4378):
                weight = {4323:.13,4328:.54,4365:.75,4371:.39,4378:.09}[row]
                paint = mix(paint,rgb(188,87,68),weight)
            elif row in (4330,4333,4336,4345,4357,4360,4363):
                stripe = {4330:0,4333:.33,4336:.94,4345:1,4357:.84,4360:.40,4363:0}[row]
                sheen = .34*max(0,front)**28 + .24*max(0,-front)**20 + .19*abs(side)**5
                color = mix(MINT,HIGHLIGHT,sheen + (.14 if row == 4336 else 0))
                paint = mix(INK,color,stripe)
            ring.append(point(u,y,z,paint))
            ankle.append((u,y,z,paint))
        follow(ring)

    # Perimeter in winding order, with an inwards scoop at the instep.
    outline = []
    for j in range(count):
        z,radius,row,sole_z,sole_radius = LAST[min(j,count-j)]
        sign = 1 if j <= half else -1
        instep = smooth(z,-35,75)*(1-smooth(z,87,165)) if sign < 0 else 0
        y = row + 54 - 16*smooth(z,85,180) + 7*instep
        undercut = 1 - .16*smooth(sole_z,35,180)
        lift = 14*smooth(sole_radius,31,76)*smooth(sole_z,80,224)
        outline.append((sign*radius+4*instep,y,z,
                        sign*sole_radius*undercut+6*instep,floor-height(sole_z)-lift,sole_z))

    for v in (.18,.42,.65,.82,.94,.98,1):
        ring = []
        for j,(u,row,z,*_) in enumerate(outline):
            start_x,start_y,start_z,base = ankle[j]
            side,front = radial[j]
            progress = v*(1-.66*smooth(z,55,160)*(1-v))
            depth = start_z + (z-start_z)*progress
            breadth = start_x + (u-start_x)*v + 3*side*math.sin(math.pi*v)*smooth(z,55,160)
            y = start_y + (row-start_y)*v
            paint = mix(base,skin(side,front),smooth(v,0,.4))
            shadow = .45*smooth(v,.73,1) + .43*smooth(v,.94,1)
            paint = mix(paint,rgb(171,80,62),shadow)
            ring.append(point(breadth,y,depth,paint))
        follow(ring)

    # A thin dark inner line, pale edge and softly rounded piping.
    edge = []
    for offset,lift,paint in ((1.2,0,INK),(2.6,-1.4,INK),(4.5,-1.6,MINT),
                              (6.6,-.6,rgb(214,236,202)),(8.0,1.3,SHADE)):
        ring = []
        edge = []
        for j,(u,row,z,*_) in enumerate(outline):
            dx = outline[(j+1)%count][0]-outline[j-1][0]
            dz = outline[(j+1)%count][2]-outline[j-1][2]
            scale = offset/math.hypot(dx,dz)
            coord = (u-dz*scale,row+lift,z+dx*scale)
            ring.append(point(*coord,paint))
            edge.append(coord)
        follow(ring)

    # Upper, rounded toe, waist and counter. The curve gains most of its
    # depth early at the toe; the back climbs almost vertically.
    for v in (.054,.13,.21,.30,.36,.41,.49,.59,.68,.74,.77,.80,.88,.95,1):
        ring = []
        for j,(_,_,_,u,row,z) in enumerate(outline):
            a,b,c = edge[j]
            k = 1-(1-v)**2
            bulge = 5+14*smooth(z,31,195)
            x = a+(u-a)*k + bulge*math.sin(math.pi*v)*math.copysign(1,u)*smooth(abs(u),0,65)
            y = b+(row-22-b)*v
            d = c+(z-c)*k + (5*smooth(z,275,330)-8*smooth(-z,70,126))*math.sin(math.pi*v)
            ring.append(point(x,y,d,polish(x,d,v)))
        follow(ring)

    # Welt to outsole, around the complete painted silhouette.
    for y,offset,paint in ((-19,-1,INK),(-18,1,EDGE),(-15,2.2,rgb(62,55,51)),
                           (-9,2.6,rgb(79,71,65)),(-4,1.8,rgb(54,48,44)),(0,0,EDGE)):
        ring = []
        for j,(_,_,_,u,row,z) in enumerate(outline):
            side,front = radial[j]
            shine = .09*abs(front)**16 if -14 < y < -4 else 0
            ring.append(point(u+offset*side,row+y,z+offset*front,
                              mix(paint,rgb(212,197,174),shine)))
        follow(ring)

    # An inset under the sole creates a continuous sole-to-heel return.
    # Span the forefoot in strips rather than triangulating the arch
    # with a single non-planar polygon.
    inset = []
    heel = ((35,19),(49,-8),(54,-40),(52,-68),(45,-92),(34,-106),(18,-114),(0,-116))
    for j,(_,_,_,u,row,z) in enumerate(outline):
        i = min(j,count-j)
        if i >= 13:
            w,d = heel[i-13]
            x = w if j <= half else -w
        else:
            # Keep the inner toe ahead of its neighbours even after the
            # inset. Retreating too far would fold the tip back on itself.
            x,d = u*.69,z-(2 if i == 0 else .8 if i == 1 else 0)
        inset.append((x,d))
    # A quiet inset in the charcoal tread. The painted grooves use the
    # closed underside itself, never a decal competing with the floor.
    for k,color in ((.22,rgb(62,55,49)),(.40,rgb(45,40,36)),(.53,EDGE)):
        ring = []
        for (_,_,_,u,y,z),(x,d) in zip(outline,inset):
            pos = mix((u,y,z),(x,floor-height(d),d),k)
            ring.append(point(*pos,color))
        follow(ring)
    pad = []
    for i,(x,d) in enumerate(inset):
        j = min(i,count-i)
        tint = rgb(65,61,55) if j <= 10 else rgb(51,46,43)
        if j in (2,5,8,11):
            tint = rgb(51,48,44)
        pad.append(point(x,floor-height(d),d,tint))
    follow(pad)
    for i in range(13):
        ids = (top[i+1], top[i], top[-i], top[-i-1])
        limb.polygon(ids if i else (ids[0],ids[1],ids[3]))
    top = top[13:count-12]
    seat = inset[13:count-12]
    for v,scale,shade in ((.05,.99,.14),(.12,1.01,.57),(.78,.93,.97),(.89,.92,.72),
                          (.94,.92,.13),(1,.87,.02)):
        ring = []
        for x,d in seat:
            paint = mix(EDGE,rgb(79,86,75),shade*(.64+.35*(abs(x)/54)))
            ring.append(point(x*scale,floor-height(d)*(1-v),-50+(d+50)*scale,paint))
        follow(ring)
    for scale,paint in ((.71,rgb(54,48,44)),(.61,rgb(40,36,33)),(.53,rgb(68,62,54))):
        follow([point(x*scale,floor,-50+(d+50)*scale,paint) for x,d in seat])
    limb.polygon(tuple(reversed(top)))
    buckle(limb,point)
    bow(limb,point)
