"""Fit the native eye aperture, lip ink and hair deformations to the 3D surfaces."""
import json
from pathlib import Path

import bpy
import numpy as np
from facial_volume import eye_x, lip_surface


HERE = Path(__file__).parent


def shape_key(obj, name, positions):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    key = obj.shape_key_add(name=name)
    key.data.foreach_set("co", np.asarray(positions, dtype=np.float32).ravel())


def register_face(rig, materials, surface_class, cranium, xyz):
    data = json.loads((HERE / "motion-art.json").read_text(encoding="utf-8"))["images"]
    material = materials[0].copy()
    material.name = "Jade | iris, paupières et lèvres"
    image = bpy.data.images.load(str(HERE / "motion-paint.png"))
    image.pack()
    next(n for n in material.node_tree.nodes if n.type == "TEX_IMAGE").image = image
    paint = (material, *materials[1:])

    def position(x, y, depth, support=cranium):
        x = eye_x(x, y)
        return xyz(x, y, support(x, y) + depth)

    def plate(name, grid, depth, basis, targets, support=cranium):
        x0, y0, x1, y1 = data[name]["crop"]
        ax, ay = data[name]["atlas"]
        nx, ny = grid
        canvas = [(x, y) for y in np.linspace(y0+.5, y1-.5, ny+1)
                  for x in np.linspace(x0+.5, x1-.5, nx+1)]
        surface = surface_class("head")
        for x, y in canvas:
            bx, by = basis(x, y)
            bx = eye_x(bx, by)
            i = surface.vertex(bx, by, support(bx, by) + depth)
            surface.uv[i] = ((ax + x - x0) / 512, 1 - (ay + y - y0) / 512)
        for row in range(ny):
            for col in range(nx):
                i = row*(nx+1) + col
                surface.face((i, i+nx+1, i+nx+2, i+1))
        obj = surface.mesh(rig, paint)
        obj.name = name + " | paint"
        for target, transform in targets.items():
            shape_key(obj, target, [position(*transform(x, y), depth, support) for x, y in canvas])

    def same(x, y):
        return x, y

    for side, direction in (("L", "Left"), ("R", "Right")):
        iris_name = f"iris.{side}"
        aperture = np.asarray(data[iris_name]["aperture"])
        lowest, highest = data[iris_name]["apertureY"]

        def place_iris(x, y, dx=0, dy=0, size=1, open_amount=1):
            # Clip at the skin boundary by returning out-of-aperture samples
            # to the same edge. Shape keys interpolate between these states.
            cx, cy = float(np.mean(aperture[:, 1:])), .5*(lowest+highest)
            py = float(np.clip(cy + (y-cy)*size + dy, lowest+.3, highest-.3))
            left = np.interp(py, aperture[:, 0], aperture[:, 1])
            right = np.interp(py, aperture[:, 0], aperture[:, 2])
            px = float(np.clip(cx + (x-cx)*size + dx, left+.27, max(left+.27, right-.27)))
            return px, lowest + (py-lowest)*open_amount

        # Linear combinations of blink and gaze cut across the curved socket.
        # Leave clearance below the closed lid (4 drawing units from the skin).
        plate(iris_name, (40,34), 3.6, place_iris, {
            "gazeLeft": lambda x,y: place_iris(x,y,dx=-26),
            "gazeRight": lambda x,y: place_iris(x,y,dx=26),
            "gazeUp": lambda x,y: place_iris(x,y,dy=-12),
            "gazeDown": lambda x,y: place_iris(x,y,dy=12),
            "irisSmall": lambda x,y: place_iris(x,y,size=.63),
            "blink"+direction: lambda x,y: place_iris(x,y,open_amount=0),
        })

        def folded(x, y):
            return x, 719

        plate(f"refusal.{side}", (28,24), 6.0, folded, {
            "refusal"+direction: same,
        })

    def shape_lips(x, y, sign):
        corners = min(1, ((x-1921)/41)**2)
        return x, y - sign*(5.2*corners-1.6)

    def closed_away(x, y):
        return x, 928

    plate("lips", (30,18), 3.0, same, {
        "mouthSmile": lambda x,y: shape_lips(x,y,1),
        "mouthFrown": lambda x,y: shape_lips(x,y,-1),
        "mouthQuietLine": lambda x,y: (1921+.76*(x-1921), y-3.8*(1-min(1, ((x-1921)/41)**2))),
        "mouthRestHide": closed_away,
    }, support=lip_surface)

    # The native lower-lid landmarks on the anatomical left eye. Draw two
    # thin ribbons following their quadratic arc, with an inset highlight.
    tear = surface_class("head")
    arc = np.array(((2073,823), (2089,822.46), (2109,813.15)))
    base_x, base_row = eye_x(*arc[1]), arc[1][1]
    bead = []
    for spread, width, tint, depth in ((1,6,(.51,.79,.85),7), (.75,2,(1,.985,.955),8)):
        start = len(tear.points)
        for s in np.linspace(-spread, spread, 15):
            t = (s+1)/2
            x,y = (1-t)**2*arc[0]+2*t*(1-t)*arc[1]+t*t*arc[2]
            for v in (0, 1):
                tear.vertex(base_x, base_row, cranium(base_x, base_row)+depth, tint)
                bead.append(position(x, y+width*v*(1-s*s), depth))
        for k in range(14):
            i = start+2*k
            tear.face((i,i+2,i+3,i+1),1)
    glint = tear.mesh(rig, materials)
    glint.name = "Larme | paupière gauche"
    shape_key(glint, "tearGlint", bead)


def fit_open_lips(obj, cranium, xyz, unit, floor):
    layout = obj.data.shape_keys.key_blocks
    base = np.array([vertex.co[:] for vertex in layout["Basis"].data])
    opened = np.array([vertex.co[:] for vertex in layout["mouthOpen"].data])
    # The 147-point native mouth carries the movement of the corners, teeth
    # and tongue. Fit the signed movement at the coordinates of the open art
    # and add it relative to Basis so it can play together with mouthOpen.
    points = np.column_stack((opened[:,0]/unit+1920, floor-opened[:,2]/unit))
    data = json.loads((HERE / "motion-art.json").read_text(encoding="utf-8"))["mouth"]
    displacement = projected_displacements(points, data)
    for name, sign in (("mouthSmile", "Positive"), ("mouthFrown", "Negative")):
        target = [bx + np.asarray(xyz(x+dx,y+dy,cranium(x+dx,y+dy)+4)) -
                  np.asarray(xyz(x,y,cranium(x,y)+4))
                  for bx, (x,y), (dx,dy) in zip(base, points, displacement[sign])]
        shape_key(obj, name, target)
    rounded = []
    for bx, (x, _, z) in zip(base, opened):
        px, row = x/unit + 1920, floor-z/unit
        nr = 929+1.26*(row-929)
        nx = 1921+.58*(px-1921)
        rounded.append(bx + np.asarray(xyz(nx,nr,cranium(nx,nr)+4)) -
                       np.asarray(xyz(px,row,cranium(px,row)+4)))
    shape_key(obj, "mouthRound", rounded)


def projected_displacements(points, source):
    """Interpolate the native vertex offsets at the coordinates of the paint."""
    triangles = np.asarray(source["triangles"])
    starts, ends, tops = np.asarray(source["positions"])[triangles].transpose((1,0,2))
    ab, ac = ends-starts, tops-starts
    area = ab[:,0]*ac[:,1] - ab[:,1]*ac[:,0]
    keep = abs(area) > 1e-4
    starts, ab, ac, area, triangles = (array[keep] for array in (starts, ab, ac, area, triangles))
    results = {suffix: [] for suffix in ("Positive", "Negative")}
    deformation = {suffix: np.asarray(source[suffix])[triangles] for suffix in results}
    for chunk in np.array_split(points, max(1, (len(points)+127)//128)):
        ap = chunk[:, None, :] - starts
        b = (ap[:,:,0]*ac[:,1] - ap[:,:,1]*ac[:,0]) / area
        c = (ab[:,0]*ap[:,:,1] - ab[:,1]*ap[:,:,0]) / area
        weights = np.stack((1-b-c,b,c), axis=-1)
        quality = weights.min(axis=-1)
        selected = quality.argmax(axis=-1)
        coefficients = np.maximum(0, weights[np.arange(len(chunk)), selected])
        coefficients /= coefficients.sum(axis=-1, keepdims=True)
        # Back surfaces include geometry outside the texture's cut-out. Let
        # their motion taper with distance from the source mesh.
        edge = np.clip(1 + 4*quality[np.arange(len(chunk)), selected], 0, 1)
        for suffix, offsets in deformation.items():
            results[suffix].extend(np.einsum("ni,nij->nj", coefficients, offsets[selected])*edge[:,None])
    return results


def fringe_flex(obj, coordinates, unit):
    """Make two signed bend shapes on the new locks, using their root-to-tip rings."""
    groups = {g.index for g in obj.vertex_groups if g.name in ("fringeTipLeft", "fringeTipRight")}
    if not groups:
        return
    along = {v.index: g.weight for v in obj.data.vertices for g in v.groups if g.group in groups}
    neighbours = {i: [] for i in along}
    for edge in obj.data.edges:
        a, b = edge.vertices
        if a in along and b in along:
            neighbours[a].append(b)
            neighbours[b].append(a)

    quick, trailing = np.zeros_like(coordinates), np.zeros_like(coordinates)
    remaining = set(along)
    while remaining:
        pending = [remaining.pop()]
        lock = []
        while pending:
            vertex = pending.pop()
            lock.append(vertex)
            for other in neighbours[vertex]:
                if other in remaining:
                    remaining.remove(other)
                    pending.append(other)
        t = np.array([along[i] for i in lock])
        points = coordinates[lock]
        if t.min() > .001 or t.max() < .999:
            raise ValueError("A fringe lock must contain both its root and its tip ring")
        length = np.linalg.norm(points[t > .999].mean(axis=0) - points[t < .001].mean(axis=0))
        # A lateral bend follows the convex forehead. The attachment itself
        # still follows the original painted fringe under its native controls.
        bend = np.zeros_like(points)
        bend[:, 0] = .14 * length * t**2
        bend[:, 1] = bend[:, 0] * np.clip(points[:, 0] / .065, -.65, .65)
        # A short lock catches up sooner. The last part of each lock also
        # trails its own upper rings, including locks on the same side.
        slow = t * np.clip((length / unit - 160) / 105, .12, .92)
        quick[lock] = bend * (1-slow[:, None])
        trailing[lock] = bend * slow[:, None]
    for name, delta in (("fringeFlexQuick", quick), ("fringeFlexTrailing", trailing)):
        shape_key(obj, name, coordinates + delta)
        obj.data.shape_keys.key_blocks[name].slider_min = -1


def register_hair(obj, unit, floor, names):
    data = json.loads((HERE / "motion-art.json").read_text(encoding="utf-8"))["hair"]
    coordinates = np.array([vertex.co[:] for vertex in obj.data.vertices])
    points = np.column_stack((coordinates[:,0]/unit+1920, floor-coordinates[:,2]/unit))
    for name in names:
        for suffix, displacements in projected_displacements(points, data[name]).items():
            base = coordinates.copy()
            delta = np.asarray(displacements)
            base[:,0] += delta[:,0]*unit
            base[:,2] -= delta[:,1]*unit
            shape_key(obj, name+suffix, base)
    if "hairCenterLeft" in names:
        fringe_flex(obj, coordinates, unit)
