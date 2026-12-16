"""Small metal and fabric fittings on Jade's mint shoes.

The wings sit over a pair of folded tails. All details are painted on
the existing vertex material, sharing the leg's weights and draw calls.
"""
import math

from body_finish import mix, rgb, smooth


INK = rgb(43,76,67)
DARK = rgb(64,112,96)
MINT = rgb(186,221,193)
PALE = rgb(225,243,216)


def buckle(limb, point):
    """Rounded brass frame and pin on the lateral side of the strap."""
    gold = rgb(244,194,71)
    deep = rgb(100,62,28)
    rings = []
    for i in range(20):
        t = math.tau*i/20
        def rounded(v):
            return math.copysign(abs(v)**.58,v)
        dy,dz = rounded(math.sin(t)),rounded(math.cos(t))
        ring = []
        for j in range(8):
            a = math.tau*j/8
            radius = math.cos(a)*3.6
            z = 1 + (18+radius)*dz
            y = 4419 + (16+radius)*dy + .12*(z+15)
            x = 56 + 3.6*math.sin(a) - ((z+15)/16)**2
            tint = mix(deep,gold,.48+.4*math.sin(a)-.11*dy)
            if j in (2,3) and i in (0,1,7,9,14,15,19):
                tint = rgb(255,244,183)
            ring.append(point(x,y,z,tint))
        rings.append(ring)
    for i,ring in enumerate(rings):
        limb.join(rings[i-1],ring)

    first = None
    for z in (-17,0,9):
        ring = []
        for j in range(8):
            a = math.tau*j/8
            x = 57.5 + 2.2*math.cos(a)
            y = 4419 + .12*(z+15) + 2.2*math.sin(a)
            ring.append(point(x,y,z,mix(gold,deep,.4+.4*math.sin(a))))
        if first is None:
            limb.polygon(tuple(ring))
        else:
            limb.join(first,ring)
        first = ring
    limb.polygon(tuple(reversed(first)))


def bow(limb, point):
    """Draw the bow on the slope of the vamp. S runs towards the toe, H
    away from the leather. This also exposes the folds in the side view.
    """
    def stitch(x,s,h,tint):
        bend = (x/75)**2
        return point(x,4580+.52*s-.85*h+17*bend,197+.85*s+.52*h-19*bend,tint)

    def ribbon(rings):
        limb.polygon(tuple(rings[0]))
        for a,b in zip(rings,rings[1:]):
            limb.join(a,b)
        limb.polygon(tuple(reversed(rings[-1])))

    # Each wing is a length of ribbon with an elliptical return. Pinch
    # both ends under the central knot, leaving an opening at either side.
    # A thin, dark selvage follows the bend instead of a solid end cap.
    sections = [(f, 0) for f in (0.,.16,.33,.51,.73,.89)]
    sections += [(1., i*math.pi/7) for i in range(8)]
    sections += [(f, math.pi) for f in (.83,.59,.32,.13,0.)]
    for sign in (-1,1):
        tails = []
        for t,rounding in ((0,.91),(.11,1),(.34,1),(.62,1),(.83,1),
                           (.935,.97),(.978,.90),(1,.81)):
            ring = []
            for i in range(16):
                a = math.tau*i/16
                radial, face = -sign*math.sin(a), math.cos(a)
                x = 8+56*t+6*t*radial
                s = 11+23*t+radial*(13+10*t)*rounding
                h = 7+5*face*rounding
                tint = mix(DARK,MINT,.18+.64*max(0,face))
                if abs(face) < .14 or t == 1:
                    tint = mix(INK,DARK,.5)
                elif t < .16:
                    tint = mix(tint,INK,.64)
                ring.append(stitch(sign*x,s,h,tint))
            tails.append(ring)
        ribbon(tails)

        loops = []
        for t,angle in sections:
            ring = []
            across, up = math.sin(angle), math.cos(angle)
            for i in range(20):
                a = math.tau*i/20
                radial, face = -sign*math.sin(a), math.cos(a)
                pleat = math.exp(-((radial+.055)/.34)**2)
                span = 15 + (24+1.6*sign)*smooth(t,0,.94)
                s = 3 - 4*t + radial*span*(1-.05*across)
                lift = (7.6 + 4.5*t - 2*pleat*(1-.56*t))
                radius = lift + 2.45*face
                x = 9 + t*(53 + 4*(2*radial**2-1)) + across*radius
                h = 20 + 2.9*math.sin(math.pi*t) + up*radius
                h += 2.1*radial*t - pleat*(1.9+1.7*up)*(1-t)
                tint = mix(DARK,MINT,.21+.70*max(0,face)*(.83+.17*up))
                if face > 0:
                    tint = mix(tint, PALE, .47*math.exp(-((radial+.55)/.27)**2))
                    tint = mix(tint, PALE, .26*across*(.5+.45*up))
                    tint = mix(tint, INK, pleat*(.96-.82*t))
                    glint = math.exp(-((radial+.36)/.17)**2)
                    tint = mix(tint, PALE, glint*.54*smooth(t,.16,.60))
                else:
                    tint = mix(tint, INK, .53+.41*(1-t))
                if abs(face) < .32:
                    tint = mix(tint, mix(INK,DARK,.31+.45*across), 1-1.6*abs(face))
                if t < .2:
                    tint = mix(tint, INK, .66-.45*t)
                ring.append(stitch(sign*x,s,h,tint))
            loops.append(ring)
        ribbon(loops)

    # Central wrap has rounded lips and a slightly pinched waist.
    rings = []
    for x,scale in ((-15,.72),(-13,.9),(-10,1),(-6,1),(0,.95),(6,1),(10,1),(13,.9),(15,.72)):
        ring = []
        for j in range(16):
            a = math.tau*j/16
            front = math.cos(a)
            s = 1-19*scale*math.sin(a)
            h = 17 + 21*scale*front
            tint = mix(DARK,MINT,.20+.72*max(0,front))
            tint = mix(tint,PALE,.75*max(0,front)**5)
            if abs(x) >= 13 or abs(front) < .16:
                tint = INK
            ring.append(stitch(x,s,h,tint))
        rings.append(ring)
    ribbon(rings)
