"""Sweep a closed, slightly keeled section down authored guides in Jade drawing units."""
import math

import numpy as np

from hair_landmarks import spline


def normalized(v):
    size = np.linalg.norm(v)
    if size < 1e-8:
        raise ValueError("Degenerate hair guide")
    return v / size


def close(surface, rows, uv, sign):
    """The angular seam is hidden on the underside and has UVs on both edges."""
    steps, n = len(rows)-1, len(rows[0])
    coords = [[uv(j/n,i/steps) for j in range(n+1)] for i in range(steps+1)]
    for i, (a, b) in enumerate(zip(rows,rows[1:])):
        p,q = coords[i:i+2]
        for j in range(n):
            k = (j+1)%n
            ids = a[j], a[k], b[k], b[j]
            corners = p[j], p[j+1], q[j+1], q[j]
            surface.face(ids[::sign], 3, corners[::sign])
    for i, winding in ((0,-sign), (-1,sign)):
        surface.face(rows[i][::winding], 3, coords[i][:-1][::winding])


def sweep(surface, atlas, kind, path, *, sign=1, azimuth=0, roll=0, steps=32, sides=16, mural=None):
    """Transport a ribbon frame along its spine without flipping at lifted tips.

    Stations are (x from the midline, row, depth, half-width, thickness).
    Azimuth fixes the facing plane at the root. Roll art-directs the final twist.
    Mirror in X only after transport so both sides carry identical paint directions.
    """
    guide = np.asarray(path, dtype=float)
    points = np.asarray([spline(guide, t) for t in np.linspace(0, 1, steps+1)])
    tangents = np.gradient(points[:, :3], axis=0)
    angle = math.radians(azimuth)
    normal = np.array([math.sin(angle), 0., math.cos(angle)])
    angles = np.arange(sides)*math.tau/sides - math.pi
    sine, cosine = np.sin(angles)[:,None], np.cos(angles)[:,None]
    rings = []
    actual = []
    previous = None
    for i, point in enumerate(points):
        tangent = normalized(tangents[i])
        if previous is not None:
            # Minimal rotation between the two adjacent tangents (Rodrigues).
            v = np.cross(previous, tangent)
            scale = 1 + previous @ tangent
            if scale < 1e-8:
                raise ValueError(f'Hair guide reverses at {kind}, station {i}')
            normal += np.cross(v, normal) + np.cross(v, np.cross(v, normal))/scale
        previous = tangent
        cross = normalized(np.cross(tangent, normal))
        normal = np.cross(cross, tangent)
        t = i/steps
        twist = math.radians(roll)*t*t*(3-2*t)
        r = math.cos(twist)*cross - math.sin(twist)*normal
        n = math.cos(twist)*normal + math.sin(twist)*cross
        width, depth = np.maximum(.25, point[3:])
        # Softer central keel. A wide mass narrows on each side before
        # turning, as on a brush stroke with a thin colour edge.
        xyz = point[:3] + width*sine*r + depth*cosine*(1-.18*sine*sine)*n
        actual.append(xyz)
        rings.append([surface.vertex(1920+sign*x, row, d) for x, row, d in xyz])
    ink = mural(np.asarray(actual)) if mural else None
    swatch = atlas.swatch(kind,ink)
    def mapped(u, v):
        # Break mirror symmetry in the strokes while preserving the drawn
        # root, tip and hidden UV seam. Never move a strand to fake lighting.
        if sign < 0 and kind in ("cheek","temple","floss","leaf","quill","bib","sea","moss"):
            warp = math.sin(math.pi*v)**2
            theta = math.pi * u
            shift = .016 * math.sin(5.1*v+.55)*math.sin(theta)**2
            u += warp * shift
            v += .018 * warp * math.cos(2.0*theta+3*v)
        return swatch(u,v)
    close(surface, rings, mapped, -sign)
    label = kind[1] if isinstance(kind,tuple) else kind
    side = "L" if sign>0 else "R"
    surface.edit_groups.append((f"Lock {len(surface.edit_groups)+1:02d} {label}.{side}",
                                [v for ring in rings for v in ring]))
    return rings


# Drawing coordinates along the rim, then the short return of each tuft.
# Store the same cross-sections for the model and the brush. The strokes
# can then describe an uninterrupted arc across more than one feather.
PINNA = np.array([
    (266,482,563,-73,8), (318,407,650,-81,64), (366,394,725,-92,86),
    (400,439,748,-104,79), (438,486,743,-116,69), (482,534,724,-134,59),
    (534,571,699,-168,44), (579,598,665,-216,29), (608,603,633,-262,15),
    (628,600,601,-301,.6),
])
BARBS = np.array([
    (25,0,0), (28,1,2), (30,3,2), (32,7,2), (33,10,1), (34,4,-3),
    (35,1,-1), (36,0,1), (38,2,2), (40,6,.5), (41,10,-1), (42,16,-5),
    (43,1,-9), (44,0,-7), (46,0,-4), (48,1,-3), (50,4,-3),
    (52,6,-5), (54,8,-8), (55,0,-8), (56,-1,-6), (59,-1,-3), (62,0,0),
])


def pinna_section(t, v):
    dx, top, bottom, d, thick = np.array([spline(PINNA, q) for q in t.ravel()]).T
    dx, top, bottom, d, thick = (line[:, None] for line in (dx, top, bottom, d, thick))
    station, flick, lift = BARBS.T
    tip = np.interp(t*66, station, flick)
    drop = np.interp(t*66, station, lift)
    y = top + (bottom-top)*v + drop*v**4
    x = dx + tip*v**5
    return x, y, d, thick


def ear(surface, part, atlas, sign):
    rows = []
    steps, sides = 66, 22
    stations = np.linspace(0, 1, steps+1)[:,None]
    angles = np.arange(sides)*math.tau/sides - math.pi
    section = (1+np.sin(angles))*.5
    xs, ys, depths, sizes = pinna_section(stations, section)
    for i, t in enumerate(stations[:,0]):
        ring = []
        for j, v in enumerate(section):
            edge = math.cos(angles[j])
            y = ys[i,j] + (6*t if sign < 0 else 0)
            # Concave bowl framed by a broad, rolled green upper edge.
            hollow = .57 * math.exp(-((v-.59)/.27)**2)
            depth = depths[i,0] + sizes[i,0]*edge*(1-hollow if edge>0 else .78)
            # Hide the root below the temple. Keep the exposed fur clear.
            recess = 84 * math.exp(-((t-.256)/.201)**2) * (1-v)**2.38
            recess += 27 * math.exp(-((t-.573)/.238)**2) * (1-v)**1.43
            x = xs[i,j] - recess
            vi = surface.vertex(1920+sign*x, y, depth)
            w = min(1.,max(0.,(t-.085)/.45))
            surface.weights[vi] = {"head":1-w, part:w}
            ring.append(vi)
        rows.append(ring)
    close(surface, rows, atlas.swatch("pinna", atlas.feathers), sign)
    surface.edit_groups.append(("Pinna", [v for ring in rows for v in ring]))
