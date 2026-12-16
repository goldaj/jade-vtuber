"""Small folds and a transverse flat seam on the front of the garment.

Refine just the painted panel. The rear, waistband, embroidery and common
edges of the legs must retain their coordinates, colours and skin weights.
"""
import math

from body_finish import mix, smooth


def paths(x, row):
    """Distances to the curved join and two short bias folds at the sides."""
    side = abs(x)
    join = row - (2286 + .00083 * x ** 2)
    fold = row - (2298 - .85 * (side - 119) + .0013 * (side - 119) ** 2)
    return join, fold


def taper(row):
    return 1 - .30 * smooth(row, 2320, 2422)


def cut_rows(surface, cloth, start, coords, protected, centre, axis):
    """Cut along the seam and the two bias folds. Cache each edge once so
    the adjacent panel receives the same point, weight and paint.
    """
    def insert(edge, t):
        a, b = edge
        weights = {}
        for i, fraction in ((a, 1-t), (b, t)):
            for name, value in surface.weights[i].items():
                weights[name] = weights.get(name, 0) + fraction * value
        point = mix(coords[a], coords[b], t)
        pigment = mix(surface.pigment[a], surface.pigment[b], t)
        index = surface.vertex(*point, pigment, binding=weights)
        coords[index] = point
        cloth.add(index)
        if a in centre and b in centre:
            centre.add(index)
        return index

    original_size = len(surface.points)
    faces = surface.faces[start:]
    if any(m != 1 for m in surface.material[start:]) or any(surface.face_uv[start:]):
        raise ValueError("The sewn region must use vertex pigment throughout")
    del surface.faces[start:]
    del surface.face_uv[start:]
    del surface.material[start:]
    for field, cuts in (
        (0, (-6.2, -2.8, 0, 2.4, 5.4)),
        (1, (-21, -17, -14, -9, -5, 0, 6, 14)),
        (2, (-57, -43, -30, -21, -14, -8, -4, 4, 8, 14, 21, 30, 43, 57)),
    ):
        def value(point):
            x, row, depth = point
            side = abs(x - axis)
            if field == 2:
                if depth < 54 or side > 87 or not 2250 < row < 2440:
                    return None
                return (x - axis) / taper(row)
            if depth <= 94 or (field == 0 and side > 183) or (field == 1 and not 75 < side < 239):
                return None
            return paths(x - axis, row)[field]

        values = {i: value(coords[i]) for i in cloth if i not in protected}
        for cut in cuts:
            middle, split = {}, []
            for face in faces:
                if not cloth.issuperset(face):
                    split.append(face)
                    continue
                ring, cross = [], []
                for i, j in zip(face, face[1:] + face[:1]):
                    ring.append(i)
                    a, b = values.get(i), values.get(j)
                    if a is None or b is None or (a < cut) == (b < cut):
                        continue
                    edge = min(i,j), max(i,j)
                    if edge not in middle:
                        if abs(a - cut) < .10:
                            mid = i
                        elif abs(b - cut) < .10:
                            mid = j
                        else:
                            mid = insert((i,j), (cut-a)/(b-a))
                            values[mid] = cut
                        middle[edge] = mid
                    cross.append(middle[edge])
                    if middle[edge] not in (i,j):
                        ring.append(middle[edge])
                if len(cross) == 2:
                    left, right = sorted(ring.index(i) for i in cross)
                    if 1 < right - left < len(ring) - 1:
                        split.extend((tuple(ring[left:right+1]), tuple(ring[right:] + ring[:left+1])))
                        continue
                split.append(tuple(ring))
            faces = split
    for face in faces:
        # A cut which ends on a panel can leave several collinear vertices
        # on one side. Fan them from the interior to avoid zero-area ears.
        if len(face) <= 4 or max(face) < original_size:
            surface.face(face, 1)
            continue
        def mean(values):
            return tuple(sum(channel) / len(face) for channel in zip(*(values[i] for i in face)))
        weights = {}
        for i in face:
            for name, value in surface.weights[i].items():
                weights[name] = weights.get(name, 0) + value / len(face)
        point = mean(coords)
        mid = surface.vertex(*point, mean(surface.pigment), binding=weights)
        coords[mid] = point
        cloth.add(mid)
        for i, j in zip(face, face[1:] + face[:1]):
            surface.face((i, j, mid), 1)


def tailor_front(surface, garment, first_face, floor, unit, axis):
    fabric = set(garment)
    groups = dict(surface.edit_groups)
    blocked = {i for name in ("taille", "bord.L", "bord.R", "marguerite")
               for i in groups["Culotte · " + name]}
    centre = set(groups["Culotte · gousset"])
    coords = {}
    for i in garment:
        x, y, z = surface.points[i]
        coords[i] = (1920 + x / unit, floor - z / unit, -y / unit)
    cut_rows(surface, fabric, first_face, coords, blocked, centre, axis)
    groups["Culotte · gousset"][:] = sorted(centre)

    def stroke(d, radius):
        return math.exp(-(d / radius) ** 2)

    for i, (x, row, depth) in coords.items():
        side = abs(x - axis)
        if i in blocked or depth <= 54 or not 2180 < row < 2430 or side > 235:
            continue
        join, bias = paths(x - axis, row)
        extent = (1 - smooth(side, 132, 157)) * smooth(depth, 104, 127)
        shadow = stroke(join, 1.65) * extent
        rim = stroke(join + 2.8, 1.8) * extent
        gather = smooth(side, 99, 145) * (1 - smooth(side, 175, 229))
        gather *= smooth(row, 2180, 2210) * (1 - smooth(row, 2298, 2320))
        crease = gather * (stroke(bias, 3.6) + .57 * stroke(bias + 14, 3.3))
        edge = gather * (stroke(bias - 6, 5) + .55 * stroke(bias + 9, 4))
        lift = .36 * rim - .38 * shadow + 1.35 * edge - 1.7 * crease
        light = 1 + .057 * rim - .172 * shadow + .075 * edge - .106 * crease
        # A soft dart continues down from the transverse seam. Ease out
        # along both directions before it reaches any shared opening.
        across = (x - axis) / taper(row)
        tension = .24 * smooth(join, -4, 3) + .76 * smooth(join, 0, 29)
        tension *= 1 - smooth(join, 80, 139)
        tension *= smooth(depth, 60, 110) * (1 - smooth(side, 46, 75))
        tuck = stroke(across, 10.5)
        swell = stroke(across, 38)
        lift += tension * (5.0 * swell - 11.5 * tuck)
        glint = stroke(abs(across) - 23, 11) * stroke(join - 47, 29)
        light += tension * (.134 * glint - .158 * tuck + .022 * swell)
        light -= .049 * tuck * stroke(join - 8, 10) * smooth(depth, 60, 110)
        px, py, pz = surface.points[i]
        surface.points[i] = (px, py - lift * unit, pz)
        surface.pigment[i] = tuple(min(1., c * light) for c in surface.pigment[i])
    return sorted(fabric)
