"""Fit the native eye aperture, lip ink and hair deformations to the 3D surfaces."""
import json
from pathlib import Path

import numpy as np
from facial_volume import eye_row, eye_x, lip_surface
from portrait_atlas import detail_materials, detail_uv


HERE = Path(__file__).parent


def shape_key(obj, name, positions):
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    key = obj.shape_key_add(name=name)
    key.data.foreach_set("co", np.asarray(positions, dtype=np.float32).ravel())


def register_lid(part, crop, rig, paint, surface_class, support, xyz):
    """Close the real opening from both edges. A blink never flattens the pupil."""
    side = part[-1]
    direction = "Left" if side == "L" else "Right"
    images = json.loads((HERE / "motion-art.json").read_bytes())["images"]
    aperture = np.asarray(images["iris." + side]["aperture"])
    x0, y0, x1, y1 = crop
    surface = surface_class(part)
    closed, refused, wide = [], [], []

    def point(name, x, row, neutral_y, closed_y, refusal_y, lift):
        bx = eye_x(x, neutral_y)
        i = surface.vertex(bx, eye_row(neutral_y), support(bx, neutral_y) + lift)
        surface.uv[i] = detail_uv(name, crop, x, row)
        # Surprise lifts the upper rim and white together, from the two
        # canthi inwards. It must not stretch the independently painted iris.
        t = min(1., max(0., (765-neutral_y)/45))
        lift_arc = 11.6 * t*t*(3-2*t) * min(1., (bottom-top)/80)
        for positions, y in ((closed, closed_y), (refused, refusal_y), (wide, neutral_y-lift_arc)):
            tx = eye_x(x, y)
            positions.append(xyz(tx, eye_row(y), support(tx, y) + lift))

    columns = 34
    for j, x in enumerate(np.linspace(x0+.5, x1-.5, columns+1)):
        samples = aperture[(aperture[:, 1] <= x) & (aperture[:, 2] >= x), 0]
        top, bottom = (samples[0], samples[-1]) if len(samples) else (759, 759)
        # Native closed lash runs slightly lower at the centre than the canthi.
        t = j / columns
        seam = 768 + 9 * (1 - (2*t-1)**2)
        inner = 1-t if side == "L" else t
        lower = min(35 * inner, .81 * (bottom - top))
        # Collapse the opening and all of the original liner at contact.
        # A trace of the longer open lash would otherwise extend past the
        # shorter, true closed sprite at the inner corner.
        guard = max(y0+4, top-52)
        rows = [y0+.5, .5*(y0+guard), guard, top-34, top-24, top-14, top-6, top,
                .75*top+.25*bottom, .5*(top+bottom), .25*top+.75*bottom,
                bottom, bottom+5, .5*(bottom+5+y1), y1-.5]
        shut = [y0+.5, .5*(y0+seam), *([seam] * (len(rows)-4)), .5*(seam+y1), y1-.5]
        anger = [0, .3, .6, 1, 1, 1, 1, 1, .75, .5, .25, 0, 0, 0, 0]
        count = len(rows)
        for row, end, amount in zip(rows, shut, anger):
            point(part, x, row, row, end, row + amount*lower, 4.3)
        # At contact the short native lash takes over from the upper lid.
        # At rest every row here lies on one curve, with zero rendered area.
        lash = np.linspace(747, 805, 7)
        for row in lash:
            point("closed." + side, x, row, top-7, row, top-7+lower, 6)
        if j:
            stride = count + len(lash)
            for k in range(stride-1):
                if k == count-1:
                    continue
                i = (j-1)*stride+k
                surface.face((i, i+1, i+stride+1, i+stride))
    obj = surface.mesh(rig, paint)
    shape_key(obj, "blink" + direction, closed)
    shape_key(obj, "refusal" + direction, refused)
    shape_key(obj, "lidWide" + direction, wide)
    return obj


def register_face(rig, materials, surface_class, cranium, xyz):
    data = json.loads((HERE / "motion-art.json").read_text(encoding="utf-8"))["images"]
    paint = detail_materials(materials)

    def position(x, y, depth, support=cranium):
        x = eye_x(x, y)
        return xyz(x, eye_row(y), support(x, y) + depth)

    def plate(name, grid, depth, basis, targets, support=cranium):
        x0, y0, x1, y1 = data[name]["crop"]
        nx, ny = grid
        canvas = [(x, y) for y in np.linspace(y0+.5, y1-.5, ny+1)
                  for x in np.linspace(x0+.5, x1-.5, nx+1)]
        if name == "lips":
            # Keep only a close skin margin around the actual stroke. A
            # rectangular guard far outside the lips could catch neighbouring
            # pigment in the last mip levels as the line collapses.
            canvas = [(x, lip_contact(x) + offset) for offset in np.linspace(-7,9,ny+1)
                      for x in np.linspace(1879,1964,nx+1)]
        surface = surface_class("head")
        for x, y in canvas:
            bx, by = basis(x, y)
            bx = eye_x(bx, by)
            i = surface.vertex(bx, eye_row(by), support(bx, by) + depth)
            surface.uv[i] = detail_uv(name, data[name]["crop"], x, y)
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
        cx, cy = float(np.mean(aperture[:, 1:])), .5*(lowest+highest)
        inward = -3 if side == "L" else 3
        x0, y0, x1, y1 = data[iris_name]["crop"]

        def place_iris(x, y, dx=0, dy=0, size=1):
            # The physical lid clips gaze, including the upper corners. Keep
            # the iris round and only trim its invisible margin to the socket.
            px = min(x1-7, max(x0+7, cx + (x-cx)*size + dx + inward))
            py = min(y1-5, max(y0+7, cy + (y-cy)*size + dy))
            return px, py

        # Tiny downward movement under a blink. The lids carry the aperture.
        plate(iris_name, (40,34), 1.8, place_iris, {
            "gazeLeft": lambda x,y: place_iris(x,y,dx=-26),
            "gazeRight": lambda x,y: place_iris(x,y,dx=26),
            "gazeUp": lambda x,y: place_iris(x,y,dy=-12),
            "gazeDown": lambda x,y: place_iris(x,y,dy=12),
            "irisSmall": lambda x,y: place_iris(x,y,size=.63),
            "blink"+direction: lambda x,y: place_iris(x,y,dy=1.5),
        })

    plate("lips", (32,8), 1.1, same, {
        "mouthSmile": lambda x,y: shape_lips(x,y,1),
        "mouthFrown": lambda x,y: shape_lips(x,y,-1),
        "mouthQuietLine": quiet_lips,
        "mouthConcern": concern_lips,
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
                tear.vertex(base_x, eye_row(base_row), cranium(base_x, base_row)+depth, tint)
                bead.append(position(x, y+width*v*(1-s*s), depth))
        for k in range(14):
            i = start+2*k
            tear.face((i,i+2,i+3,i+1),1)
    glint = tear.mesh(rig, materials)
    glint.name = "Larme | paupière gauche"
    shape_key(glint, "tearGlint", bead)


# Use the same signed curve for the visible contact stroke and every row
# of the closed oral opening. One line remains at any sub-frame position.
def lip_contact(x):
    t = min(1.0, abs(x-1921.5)/37.5)
    return 931 - 7.4*t*t - 1.45*t**4


def shape_lips(x, y, sign):
    corners = min(1., ((x-1921.5)/37.5)**2)
    if sign > 0:
        return x, y - 3.65*corners + 1.42
    return x, y + 7.28*corners - 2.92


def quiet_lips(x, y):
    return 1921+.76*(x-1921), y-3.8*(1-min(1, ((x-1921)/41)**2))


def concern_lips(x, y):
    """Local corner drop for sorrow and refusal. Keep the centre soft."""
    t = min(1., abs((x-1921.5)/37.5))
    return x, y + 8.6*t*t - 3.2


def closed_away(x, _y):
    # The lower drawing takes over at .09, on the upper arc of the
    # 3D opening. Beyond that point, only the animated lips are visible.
    contact = lip_contact(x)
    t = min(1., abs(x-1921.5)/37.5)
    top = 926.+5.7*t*t+6*t**6
    return x, contact + .0696*(top-contact)


def fit_open_lips(obj, cranium, xyz, unit, floor):
    layout = obj.data.shape_keys.key_blocks
    base = np.array([vertex.co[:] for vertex in layout["Basis"].data])
    opened = np.array([vertex.co[:] for vertex in layout["mouthOpen"].data])
    # The 147-point native mouth carries the movement of the corners, teeth
    # and tongue. Fit the signed movement at the coordinates of the open art
    # and add it relative to Basis so it can play together with mouthOpen.
    points = np.column_stack((opened[:,0]/unit+1920, floor-opened[:,2]/unit))
    data = json.loads((HERE / "motion-art.json").read_text(encoding="utf-8"))["mouth"]
    # The ink reaches slightly outside the triangulated control cage at
    # each corner. Fit a smooth field there, instead of abruptly reducing
    # deformation to zero at the last triangle. All 147 source samples are
    # retained and checked in drawing units.
    def field(samples):
        x,y = ((np.asarray(samples)-[1922.5,945])/[37.5,25]).T
        return np.array([x**i*y**j for i in range(5) for j in range(5-i)]).T

    design = field(data["positions"])
    displacement = {}
    for direction in ("Positive","Negative"):
        weights = np.linalg.lstsq(design,data[direction],rcond=None)[0]
        if np.max(abs(design @ weights - data[direction])) > .40:
            raise ValueError(f"{direction} lip arc departs from the native controls")
        displacement[direction] = field(points) @ weights
    for name, sign in (("mouthSmile", "Positive"), ("mouthFrown", "Negative")):
        target = [bx + np.asarray(xyz(x+dx,y+dy,cranium(x+dx,y+dy)+4)) -
                  np.asarray(xyz(x,y,cranium(x,y)+4))
                  for bx, (x,y), (dx,dy) in zip(base, points, displacement[sign])]
        shape_key(obj, name, target)
    # Each column must stay collapsed at zero opening, including when a
    # negative expression or the quiet surprise pulls the resting line.
    for name, transform in (
        ("mouthSealSmile", lambda x, y: shape_lips(x, y, 1)),
        ("mouthSealFrown", lambda x, y: shape_lips(x, y, -1)),
        ("mouthSealQuiet", quiet_lips),
        ("mouthConcern", concern_lips),
    ):
        contact = []
        for x, _ in points:
            px, row = transform(x, lip_contact(x))
            contact.append(xyz(px, row, cranium(px, row) + 1.8))
        shape_key(obj, name, contact)
    # Moderate vowels are narrower than the full-open painting. The
    # neutral drawing drops its corners into that intermediate position.
    # This is independent of smiling and of the rounded Surprise.
    gathered = []
    rounded = []
    for bx, (x, _, z) in zip(base, opened):
        px, row = x/unit + 1920, floor-z/unit
        middle_x = 1922.5+.806*(px-1922.5)
        middle_y = row + 3.35*((px-1922.5)/36.5)**2 - 1.16
        gathered.append(bx + np.asarray(xyz(middle_x,middle_y,cranium(middle_x,middle_y))) -
                        np.asarray(xyz(px,row,cranium(px,row))))
        nr = 929+1.26*(row-929)
        nx = 1921+.58*(px-1921)
        rounded.append(bx + np.asarray(xyz(nx,nr,cranium(nx,nr)+4)) -
                       np.asarray(xyz(px,row,cranium(px,row)+4)))
    shape_key(obj, "mouthGather", gathered)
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


def register_drape(obj, unit, floor):
    """Bend whole rings over the blouse. Neither the roots nor the head scale move."""
    coords = np.array([vertex.co[:] for vertex in obj.data.vertices])
    groups = {g.index: [] for g in obj.vertex_groups if g.name.startswith("Lock ")}
    for vertex in obj.data.vertices:
        for record in vertex.groups:
            if record.group in groups:
                groups[record.group].append(vertex.index)
    caps = {min(face.vertices): len(face.vertices) for face in obj.data.polygons if len(face.vertices)>4}
    near = np.zeros_like(coords)
    trailing = np.zeros_like(coords)

    def smooth(t):
        t = np.clip(t, 0, 1)
        return t*t*(3-2*t)

    for ids in groups.values():
        rings = np.array(ids).reshape(-1, caps[ids[0]])
        center = coords[rings].mean(axis=1)
        row = floor - center[:,2]/unit
        along = np.linspace(0, 1, len(rings))
        gain = smooth((row - 884)/287) * smooth(along/.52)
        # Clear the seam at the crest of a breath. The last third has
        # more freedom to swing than the section lying on the shoulder.
        free = smooth((row - 1120)/176)
        offset = np.column_stack((np.sign(center[:,0]) * (.95+.6*free),
                                 -(.6+2.6*free), 2.45-.85*free))
        delta = offset * gain[:,None] * .001
        delay = smooth((along - .38)/.62) * (.44+.51*free)
        near[rings] = (delta*(1-delay[:,None]))[:,None,:]
        trailing[rings] = (delta*delay[:,None])[:,None,:]
    if not groups:
        raise ValueError(f"{obj.name}: missing shoulder lock rings")
    shape_key(obj, "breathHair", coords+near)
    shape_key(obj, "breathTip", coords+trailing)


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
