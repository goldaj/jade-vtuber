"""One continuous skinned hand, including the thumb web and four fingertips.

The wrist loop has 40 vertices. At the knuckles its two long edges are
split into four equal runs of four edges. Shared bridges at the three
commissures complete the four independent 16-vertex finger rings. A patch
on the radial edge of the palm is extruded into the opposable thumb.
"""
import math

from body_finish import mix, rgb, skin, smooth


def soften_joint(surface, vertices):
    """Fair the palm at the thumb opening and the four knuckles.

    Only shared edges are used, so neighbours on separate fingers cannot
    attract each other as they would with a spatial smoothing brush.
    """
    neighbours = {vi: set() for vi in vertices}
    for face in surface.faces:
        for i,vi in enumerate(face):
            if vi in neighbours:
                neighbours[vi].update((face[i-1],face[(i+1)%len(face)]))
    for _ in range(5):
        changes = {}
        for vi,adjacent in neighbours.items():
            amount = vertices[vi]
            changes[vi] = tuple((1-amount)*v + amount*sum(surface.points[k][axis] for k in adjacent)/len(adjacent)
                                for axis,v in enumerate(surface.points[vi]))
        for vi,v in changes.items():
            surface.points[vi] = v


def hand(limb, wrist, x, z):
    def point(u, row, w, paint):
        # The hands lie gently beside the skirt. The fingers curl back
        # towards the fabric, so their tips never form a flat fan.
        drift = .425*(row-2480) + 24*smooth(row,2530,2660) - 6*smooth(row,2760,2850)
        return limb.point(x+drift+u, row, z+6*smooth(row,2480,2650)+w, paint)

    # (lateral offset, row at cleft, depth) along the four knuckles.
    landmarks = ((3,2672,79), (10,2660,39), (10,2663,-1), (3,2674,-39), (-5,2691,-73))

    def web(i,j):
        n = min(3,i//4)
        along = i/4-n
        u,row,w = mix(landmarks[n], landmarks[n+1], along)
        outer = 1-j*.5
        arch = math.sin(math.pi*along)
        u += outer*(20 + 4*arch) + 3*arch
        row += 5*arch - 5*(1-outer**2)
        w += 3*(1-outer**2)*((i == 0)-(i == 16))
        return u,row,w

    # Start at the leading edge and walk around the back of the hand.
    border = ([(0,2),(0,1)] + [(i,0) for i in range(17)] +
              [(16,j) for j in (1,2,3)] + [(i,4) for i in range(16,-1,-1)] + [(0,3)])
    # Blend the round wrist into the flattened metacarpals.
    rings = [wrist]
    for k,row in enumerate((2500,2520,2553,2586,2616,2640)):
        ring = []
        flatten = smooth(row,2510,2670)
        thenar = math.exp(-((row-2590)/67)**2)
        for j,(ix,iy) in enumerate(border):
            if k in (2,3) and 34 < j < 40:
                # Interior of the thumb opening.
                ring.append(None)
                continue
            t = math.tau*j/40
            outer, front = math.sin(t), math.cos(t)
            q,r,w = web(ix,iy)
            # Round the pad at the base of the thumb. Keep the palm
            # hollow beside it instead of swelling the whole hand.
            h = max(0, -outer)*max(0,front)
            u = (43 + 4*thenar)*outer - 21*thenar*h
            u,depth = mix((u, (76+8*thenar)*front), (q,w), flatten)
            pigment = skin(outer, front)
            ridge = .5+.5*math.cos(math.pi*ix*.5)
            if outer > 0:
                specular = flatten*outer*(1-ridge)
                pigment = mix(pigment, rgb(255,251,237), .56*specular)
            else:
                # The hollow and pad read as gentle strokes on the inside,
                # while the thumb stays light on the frontal silhouette.
                hollow = math.exp(-((depth-.51*(row-2600))/34)**2)
                palm = thenar*max(0,-outer)
                pigment = mix(pigment, rgb(255,228,209), .53*palm*(1-hollow))
                pigment = mix(pigment, rgb(203,112,91), .32*thenar*h+.15*hollow*palm)
            ring.append(point(u,row + flatten*(r-2660)*.65,depth,pigment))
        rings.append(ring)
        limb.join(rings[-2],ring,range(34,40) if 2 <= k < 5 else ())

    # All four proximal loops share their base with the palm. The three
    # interior bridges have only two faces per edge, even down in a cleft.
    ids = {}
    for i in range(17):
        for j in range(5):
            if (i,j) not in border and i%4:
                continue
            u,r,w = web(i,j)
            shade = math.sin(math.pi*j/4) + .28*(i%4 == 0)
            paint = mix(skin(1-j*.5,w/80),rgb(175,87,68),.68*shade)
            ids[(i,j)] = point(u,r,w,paint)
    limb.join(rings[-1], [ids[b] for b in border])

    smoothing = {vi:.48 for vi in (*ids.values(), *rings[-1])}

    def finger(root, u, row, w, length, radius, bend, spread, thumb=False):
        count = len(root)
        # Knuckles are a touch broader, pads fuller on the palm side;
        # the last loops converge to a soft tip. Rose on the distal
        # phalanx echoes the warm shade in the approved profile study.
        profile = ((.092,1.03),(.22,.97),(.335,.94),(.386,1.0),(.43,.965),(.55,.90),
                   (.642,.866),(.691,.902),(.729,.864),(.761,.82),(.790,.807),(.804,.794),
                   (.85,.78),(.89,.73),(.937,.63),(.953,.555),(.964,.49),(.981,.37),(.994,.21))
        for t,scale in profile:
            ring = []
            curl = smooth(t,.13,1)
            if thumb:
                cu = u - 3*smooth(t,0,.39) + 5*curl - 7*smooth(t,.72,1)
                cw = w + 16*smooth(t,0,.65) - 6*smooth(t,.72,1)
            else:
                cu = u + 8*math.sin(math.pi*t) - bend*curl
                cw = w + spread*curl
            for j in range(count):
                tilt = 1-smooth(t,.12,.43) if thumb else 0
                theta = math.tau*j/count - (math.pi/3*(1+.58*tilt) if thumb else 0)
                ox,oz = math.sin(theta),math.cos(theta)
                dorsal = oz if thumb else ox
                rad = radius*scale
                tone = .05 + .32*(1-dorsal) + .25*(1-abs(dorsal))
                paint = mix(rgb(255,235,219), rgb(231,169,149), min(1,tone))
                rose = smooth(t,.47,.59)*(.45+.06*(1-dorsal))
                paint = mix(paint,rgb(237,150,144),rose)
                # Warm reflected shadow where neighbouring digits almost
                # touch. Retain a line on the joints in the palm view.
                edge = (1-abs(dorsal))**2 * (1-.76*curl)
                bend_line = t == .691 or (t == .386 and not thumb)
                crease = max(0,-dorsal)**2*bend_line
                paint = mix(paint,rgb(169,79,64),.59*edge+.23*crease)
                if t >= .76:
                    pad = max(0,-dorsal)**2*math.exp(-((t-.86)/.085)**2)
                    paint = mix(paint,rgb(255,215,193),.42*pad)
                if .790 <= t <= .953 and dorsal >= .68:
                    nail = rgb(255,225,214) if t < .937 else rgb(255,243,226)
                    if t == .85 and dorsal > .98:
                        nail = rgb(255,253,242)
                    line = .69 if dorsal < .86 or t in (.790,.953) else 0
                    paint = mix(nail,rgb(202,109,91),line)
                y = row + t*length + tilt*rad*(.58*ox-.84*oz)
                if bend_line:
                    y -= 3*crease
                # Arch the cuticle and the free edge in opposite directions.
                if dorsal >= .68:
                    curve = smooth(t,.729,.790)*(1-smooth(t,.804,.85))
                    curve -= smooth(t,.89,.953)*(1-smooth(t,.953,.994))
                    y -= 13*(dorsal-.80)*curve
                uid = point(cu + rad*ox*(1.17-.10*t), y, cw+rad*oz, paint)
                if t <= (.22 if thumb else .092):
                    smoothing[uid] = .68 if thumb else .3
                ring.append(uid)
            limb.join(root,ring)
            root = ring
        tip = point(u-5 if thumb else u-bend, row+length, w+10 if thumb else w+spread,
                    rgb(236,161,147))
        for j,vi in enumerate(root):
            limb.polygon((vi,tip,root[(j+1)%count]))

    for n,features in enumerate((
        (11,2666,59,189,18.1,50,-10),
        (13,2662,19,213,18.3,67, -4),
        ( 7,2670,-20,186,17.1,69,  1),
        ( 0,2684,-56,137,15.2,64,  6),
    )):
        i = 4*n
        path = ([(i,2),(i,1)] + [(k,0) for k in range(i,i+5)] +
                [(i+4,j) for j in (1,2,3)] + [(k,4) for k in range(i+4,i-1,-1)] + [(i,3)])
        finger([ids[p] for p in path], *features)

    # Extrude the radial opening, including its whole perimeter. The thumb
    # nail faces forward, unlike those on the four dorsal fingers.
    thumb = (rings[2][34:] + [rings[i][0] for i in (2,3,4,5)] +
             rings[5][39:33:-1] + [rings[i][34] for i in (4,3)])
    smoothing.update({vi:.73 for vi in thumb})
    finger(thumb, -41,2573,82,191,19.5,0,0,True)
    soften_joint(limb.surface,smoothing)
