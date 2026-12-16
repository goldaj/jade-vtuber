"""Continue Jade's r21 arm and leg paint onto the new hands and shoes.

All measurements here are in front drawing pixels. Each side keeps its
original asymmetry. Local X always increases outwards, including the right
hand. Arms retain their individual surfaces. The legs share a sewn garment
and keep each side's own atlas, armature weights and materials.
"""
import math

import numpy as np

from body_finish import mix, rgb, skin, smooth
from hand_sculpt import hand
from shoe_sculpt import shoe
from briefs import sew_briefs


class Limb:
    """Front/back are common, left/right mirrored with outward winding."""
    def __init__(self, surface):
        self.surface = surface
        self.sign = 1 if surface.part.endswith(".L") else -1

    def point(self, lateral, row, depth, pigment):
        return self.surface.vertex(1920 + self.sign*lateral, row, depth, pigment)

    def polygon(self, ids, material=1, tex=None):
        if self.sign < 0:
            ids = ids[::-1]
            if tex:
                tex = tex[::-1]
        self.surface.face(ids, material, tex)

    def join(self, start, end, skip=()):
        count = len(start)
        for j in range(count):
            if j not in skip:
                k = (j+1) % count
                self.polygon((start[j], end[j], end[k], start[k]))


def arm_paint(row, side, front):
    """The measured back strip contains dress and hair pixels below the
    cuff. Continue the painted skin to the back with a warm elbow and a
    narrow reflection along the outer forearm.
    """
    pigment = mix(skin(side, front),rgb(253,226,209),.46)
    elbow = math.exp(-((row-1984)/83)**2)
    wrist = math.exp(-((row-2440)/65)**2)
    glint = math.exp(-((side-.80)/.14)**2-((row-2220)/161)**2)
    blush = (.18*elbow+.07*wrist)*(.73-.27*front)+.08*(1-side)
    pigment = mix(pigment,rgb(223,141,117),blush)
    pigment = mix(pigment,rgb(255,244,227),.46*glint)
    return mix(pigment,skin(side,front),smooth(row,2370,2480))


def draw_skin(limb, data, depth_at, sleeve_shadow, uv, turn_uv, pixels, reverse, arm):
    """Project native front paint, with clean underpainting on hidden sides."""
    s = limb.surface
    part, sign = s.part, limb.sign
    count = 40
    profile = np.array(data)
    # Softly resample one source-pixel flutter in the traced silhouette.
    # Keep the original bounds for UVs so the artwork itself stays put.
    contour = np.stack([np.convolve(np.pad(column, 2, mode="edge"),
                         (.09,.24,.34,.24,.09), mode="valid")
                        for column in profile.T[1:3]])
    if arm:
        # Two loops parallel to the actual diagonal sleeve edge carry the
        # boundary of its shadow. The supporting arm remains one shell.
        rows = [1512,1550,1585,1617,1625,1652,1684] + [r for r in profile[::3,0] if 1703 < r < 2450] + [2460,2480]
        start, end = 1740, 2360
    else:
        rows = [2700, 2810] + [r for r in profile[::3,0] if 2840 < r < 4180] + [4190, 4210]
        start, end = 3100, 4100
    first = next(i for i,row in enumerate(rows) if row >= start)
    last = next(i for i,row in enumerate(rows) if row >= end)
    previous = None
    for i, row in enumerate(rows):
        ring = []
        left, right = (float(np.interp(row, profile[:,0], column)) for column in profile.T[1:3])
        paint_mid, paint_radius = (left+right)*.5, (right-left)*.5
        low, high = (float(np.interp(row, profile[:,0], column)) for column in contour)
        mid, radius = (low+high)*.5, (high-low)*.5
        centre = sign*(mid-1920)
        if arm and row < 1630:
            # The first measured pixels belong to the diagonal cuff. Keep
            # the full arm section until both sides are clear of the seam.
            centre = 366 if sign == 1 else 363
            radius = {1512:55, 1550:69, 1585:72}.get(row,73)
        elif not arm and row < 2840:
            centre, radius = (157 if sign == 1 else 216), 146
        centre_z = depth_at(part, mid, row, math.pi*.5, radius, mid)
        depth = depth_at(part, mid, row, 0, radius, mid) - centre_z
        for j in range(count):
            t = math.tau*j/count
            outer, front = math.sin(t), math.cos(t)
            angle = (sign*t)%math.tau
            x = paint_mid + sign*outer*paint_radius
            z = centre_z + depth*front
            if not arm:
                z -= 13*max(0, -front)*math.exp(-((row-3860)/315)**2)
            u,v = uv(part,x,row)
            source = pixels[int(v*pixels.shape[0]),int(u*pixels.shape[1]),:3]
            use_front = smooth(front,.38,.77)*(1-smooth(row,rows[last],rows[-1]))
            actual_row = row
            if arm:
                paint = mix(arm_paint(row,outer,front),source,use_front)
                if i <= first:
                    follow = min(1., (row-1550)/67, (1703-row)/78)
                    actual_row -= max(0.,follow) * (37*outer + 5*front)
                    cuff = sleeve_shadow(actual_row,outer,front)
                    paint = mix(cuff,paint,smooth(row,1680,rows[first]))
            else:
                # The reference obscures the thigh with the painted fingers
                # and the old hem. Only sample unobstructed rows from that
                # side and back image, also stopping before the old strap.
                # The profile drawing places the flexion line about 90
                # source pixels lower than the front. Align the two shadows
                # through the three-quarter arc to avoid a second knee.
                turn = smooth(front,-.2,.25)*math.exp(-((row-3380)/165)**2)
                visible = min(3870,max(3160,row+(83+20*outer)*turn))
                a,b = turn_uv(part,angle/math.tau,visible)
                side = reverse[int(b*reverse.shape[0]),int(a*reverse.shape[1]),:3]
                paint = mix(side,skin(outer,front),smooth(row,3870,4210)+.72*turn)
                paint = mix(paint,source,use_front)
                line = 2830+24*outer-17*front
                shade = rgb(202+9*front,141+11*front,122+11*front)
                paint = mix(shade,paint,smooth(row,line,line+198))
            vi = limb.point(centre + radius*outer, actual_row, z, paint)
            s.uv[vi] = u,v
            ring.append(vi)
        if previous is None:
            opening = ring
            if arm:
                limb.polygon(tuple(ring))
        elif first < i <= last:
            for j in range(count):
                k = (j+1)%count
                ids = (previous[j], ring[j], ring[k], previous[k])
                front = math.cos(math.tau*(j+.5)/count)
                limb.polygon(ids, 0 if front >= .77 else 1)
        else:
            limb.join(previous, ring)
        previous = ring
    return previous, centre, centre_z, opening


def relax_hand(limb, floor, unit):
    """Turn the fingers around the curve of the skirt from the elbow down."""
    for i, (x, y, z) in enumerate(limb.surface.points):
        row = floor - z/unit
        if row <= 1810:
            continue
        lateral = limb.sign*x/unit
        forward = -y/unit
        forearm = smooth(row, 1935, 2480)
        turn = smooth(row, 2240, 2660)
        curl = smooth(row, 2500, 2850)
        flex = smooth(row, 2480, 2730)
        elbow = smooth(row, 1810, 2820)
        drift = (13 if limb.sign == 1 else -3)*forearm + 43*flex
        drift += (11 if limb.sign == 1 else -14)*curl
        # The thumb is on the leading edge. Roll the palm inwards so
        # the fingers rest along one arc, just clear of the fabric.
        angle = math.radians(18)*turn
        spread = (563 if limb.sign == 1 else 575) + .39*(row-2480)
        u, v = lateral-spread, forward+44
        lateral += (math.cos(angle)-1)*u-math.sin(angle)*v - drift
        forward += math.sin(angle)*u+(math.cos(angle)-1)*v + 234*elbow
        limb.surface.points[i] = (limb.sign*lateral*unit, -forward*unit, z)


def build_arm(surface, rig, mats, data, depth_at, sleeve_shadow, uv, turn_uv, pixels, reverse, floor, unit):
    limb = Limb(surface)
    ring, centre, z, _ = draw_skin(limb, data, depth_at, sleeve_shadow, uv, turn_uv, pixels, reverse, True)
    hand(limb, ring, centre, z)
    relax_hand(limb, floor, unit)
    return surface.mesh(rig, mats)


def build_lower_body(surface_class, rig, mats, parts, depth_at, uv, turn_uv, pixels, reverse, floor, unit):
    lower = surface_class("lowerBody")
    openings = {}
    for side in ("L", "R"):
        name = "upperLeg." + side
        limb = Limb(surface_class(name))
        ring, centre, _, opening = draw_skin(
            limb, parts[name]["sections"], depth_at, None, uv, turn_uv, pixels, reverse, False
        )
        shoe(limb, ring, centre, floor)
        offset = lower.attach(limb.surface)
        openings[side] = [offset + i for i in opening]
        lower.edit_groups.append(("Jambe." + side, list(range(offset, len(lower.points)))))
    sew_briefs(lower, openings, floor, unit)
    return lower.mesh(rig, mats)
