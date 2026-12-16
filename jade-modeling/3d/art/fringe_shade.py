"""Bake a soft, warm fringe shadow from the actual sculpt into Jade's skin.

The broad penumbra is painted at rest, like the shading under the chin. Only
skin in the face island is tinted. Do not copy a sharp stationary outline of
individual locks, which have their own flex during a head turn.
"""

from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np

from facial_volume import BOTTOM, TOP
from hair_projection import pixels, sample, UNIT
from portrait_atlas import ATLAS_WIDTH, HEAD_HEIGHT, arc_u, head_row, head_rows


def blur(mask, passes):
    # This array crosses the UV seam at the middle of the forehead.
    for _ in range(passes):
        edge = np.pad(mask, 1, mode="edge")
        mask = .25 * (edge[:-2,1:-1] + edge[2:,1:-1] + edge[1:-1,:-2] + edge[1:-1,2:])
    return mask


def tint_portrait(head, fringe, image, rows, count):
    # Follow the same remapped longitudes and rows as the actual UVs.
    # Work in texels either side of u=0, then duplicate the seam exactly.
    points = np.array([v.co[:] for v in head.data.vertices]).reshape(-1,count,3)
    half = count//2
    points = np.roll(points, half, axis=1)
    columns = np.array([arc_u(i/count)*(ATLAS_WIDTH-1) for i in range(-half,count-half)])
    sections = np.array([head_row(r, TOP, BOTTOM) for r in rows])
    us = np.arange(-720, 721, 4)
    vs = np.arange(60, 681, 4)
    x = np.interp(us, columns, np.arange(count))
    y = np.interp(vs, sections, np.arange(len(rows)))
    grid = sample(points, x[None,:], y[:,None])
    mesh = fringe.data
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices],
                                [p.vertices[:] for p in mesh.polygons])
    # A high frontal key and a wide fill. Shade just the fringe/cheek
    # interaction without turning the dark rear hair into facial shadows.
    def exposure(position):
        origin = Vector(position)
        strength = 0.
        for across, rise in ((-.09,.25),(.10,.24),(.01,.39)):
            direction = Vector((across,-1,rise))
            d = tree.ray_cast(origin, direction, .064)[3]
            if d is not None:
                strength += max(0., min(1., (0.064-d)/.035))
        return strength / 3

    mask = np.array([exposure(p) for p in grid.reshape(-1,3)]).reshape(grid.shape[:2])
    mask = .74*blur(mask,2) + .26*blur(mask,21)
    # The moving eyelids carry separate skin guards. Blend the cast
    # shadow out *before* each moving boundary to keep it unbroken on a blink.
    r = np.interp(vs,sections,rows)[:,None]
    dx = np.abs(grid[:,:,0]/UNIT)
    def ease(a,b,v):
        t = np.clip((v-a)/(b-a),0,1)
        return t*t*(3-2*t)
    eye = ease(26,52,dx) * (1-ease(236,258,dx))
    mask *= 1-eye * ease(647,681,r) * (1-ease(832,855,r))
    cols = np.arange(ATLAS_WIDTH)
    cols = np.where(cols>ATLAS_WIDTH//2, cols-(ATLAS_WIDTH-1), cols)
    u = (cols-us[0])/4
    v = (np.arange(HEAD_HEIGHT)-vs[0])/4
    opacity = sample(mask[:,:,None],u[None,:],v[:,None])
    angles = np.clip((711-abs(cols))/128,0.,1.)
    row = head_rows(TOP,BOTTOM)
    fade = np.clip((row-612)/42,0.,1.) * np.clip((934-row)/54,0.,1.)
    opacity *= (angles[None,:] * fade[:,None])[:,:,None]
    data = pixels(image)
    face = data[:HEAD_HEIGHT,:,:3]
    # A small white patch uncovered above each eyebrow is part of the
    # source hidden by the 2D fringe. Restore a warm forehead here.
    high = ease(620,642,row) * (1-ease(669,684,row))
    highlight = high[:,None] * angles[None,:] * ease(.935,.985,face[:,:,2])
    face += (np.array([.996,.904,.834])-face) * highlight[:,:,None]
    face *= 1-opacity*np.array([.018,.296,.289])
    # The low sun on the 2D portrait gives the cheeks a soft apricot blush.
    # Feather it below the animated lower eyelid, away from its skin guard.
    cheek = np.exp(-((np.abs(cols)-239)/85)**2)
    warmth = ease(829,842,row) * (1-ease(847,885,row))
    face *= 1-(warmth[:,None]*cheek[None,:])[:,:,None]*np.array([.002,.042,.053])
    image.pixels.foreach_set(np.ascontiguousarray(data[::-1]).ravel())
    image.update()
    image.pack()


def obstruction(objects):
    vertices = []
    polygons = []
    for ob in objects:
        offset = len(vertices)
        vertices.extend(v.co for v in ob.data.vertices)
        polygons.extend(tuple(offset+i for i in f.vertices) for f in ob.data.polygons)
    return BVHTree.FromPolygons(vertices, polygons)


def tint_skirt(cloth, arms):
    """The relaxed palms cast a soft contact on the actual side pleats."""
    from hair_projection import FLOOR
    from skirt import COUNT, RINGS, SCALLOPS, SIZE, SAMPLES, scallop_phase, shape_rings

    tree = obstruction(arms)
    theta = -np.pi + (np.arange(COUNT)//SAMPLES + scallop_phase()) * (2*np.pi/SCALLOPS)
    x, row, depth = shape_rings(theta)
    grid = np.stack((x-1920, -depth, FLOOR-row), axis=-1)*UNIT
    # Match the UVs of the outer panel. The lining and seam at the back
    # are out of range of the fingers. The cast is deliberately softer than
    # a fabric fold, even at the fingertips closest to the skirt.
    height, width = SIZE[1], SIZE[0]
    x_grid = np.linspace(-np.pi, np.pi, width//5+1)
    y_grid = np.linspace(RINGS[0,0], RINGS[-1,0], height//5+1)
    points = sample(grid, np.interp(x_grid, theta, np.arange(COUNT))[None,:],
                    np.interp(y_grid, RINGS[:,0], np.arange(len(RINGS)))[:,None])
    mask = np.zeros(points.shape[:2])
    for i, j in np.argwhere(abs(points[...,0]) > .096):
        p = Vector(points[i,j])
        d = tree.find_nearest(p, .028)[3]
        if d is None:
            continue
        side = 1 if p.x > 0 else -1
        cast = 0.
        for along in (-.40, -.03, .34):
            hit = tree.ray_cast(p, Vector((side*.83,along,1)), .032)[3]
            if hit is not None:
                cast += (1-hit/.032)/3
        mask[i,j] = .64*(1-d/.028)**2 + .36*cast
    mask = .35*blur(mask,1) + .65*blur(mask,5)
    density = sample(mask[:,:,None],np.linspace(0,len(x_grid)-1,width)[None,:],
                     np.linspace(0,len(y_grid)-1,height)[:,None])
    image = next(n.image for n in cloth.data.materials[0].node_tree.nodes if n.type == "TEX_IMAGE")
    ink = pixels(image)
    ink[:,:,:3] *= 1 - density*np.array([.243,.146,.11])
    image.pixels.foreach_set(np.ascontiguousarray(ink[::-1]).ravel())
    image.pack()


def tint_shoulders(bodice, locks):
    """Bake short-range, cool contact tones from the actual shoulder locks."""
    from bodice_paint import CUFFS, FRONT, SIZE, ease

    tree = obstruction(locks)

    # Work in the three original UV islands. Only the outside is painted.
    mesh = bodice.data
    image = next(n.image for n in mesh.materials[0].node_tree.nodes if n.type == "TEX_IMAGE")
    ink = pixels(image)
    uv = mesh.uv_layers.active.data
    chart = {}
    for face in mesh.polygons:
        if face.material_index:
            continue
        for i in face.loop_indices:
            u, v = uv[i].uv
            col = round(u*SIZE[0] - .5, 2)
            row = round((1-v)*SIZE[1] - .5, 2)
            chart[row,col] = mesh.vertices[mesh.loops[i].vertex_index].co[:]

    def shade(p):
        origin = Vector(p)
        distance = tree.find_nearest(origin, .033)[3]
        if distance is None:
            return 0.
        proximity = 1 - distance/.033
        # The collar lives in the same painting as the warm neck. Keep
        # the shadow small and soft, so a moving tip can lift off the cloth.
        forward = 1 if p[1] > .02 else -1
        cast = 0.
        for across in (-.26, .08, .30):
            d = tree.ray_cast(origin, Vector((across,forward*.60,1)), .037)[3]
            if d is not None:
                cast += (1 - d/.037)/3
        return .60 * proximity**2 + .40 * cast

    for x, y, w, h in (FRONT, *CUFFS.values()):
        patch = {(r,c): v for (r,c),v in chart.items() if x <= c < x+w and y <= r < y+h}
        rows = sorted({r for r,c in patch})
        cols = sorted({c for r,c in patch})
        values = np.array([[patch[r,c] for c in cols] for r in rows])
        us = np.linspace(x, x+w-1, 1+w//6)
        vs = np.linspace(y, y+h-1, 1+h//6)
        points = sample(values, np.interp(us,cols,np.arange(len(cols)))[None,:],
                         np.interp(vs,rows,np.arange(len(rows)))[:,None])
        mask = np.array([shade(p) for p in points.reshape(-1,3)]).reshape(points.shape[:2])
        mask = .5*mask + .5*blur(mask, 3)
        sx = np.linspace(0,len(us)-1,w)
        sy = np.linspace(0,len(vs)-1,h)
        density = sample(mask[:,:,None], sx[None,:], sy[:,None])
        color = ink[y:y+h, x:x+w, :3]
        # The skin peeking through the V is split across two materials.
        # Fade on the green side of that line, so the cast ends on the fabric.
        green = ease(color[:,:,1]-color[:,:,0], .005, .092)
        color *= 1 - density*green[:,:,None] * np.array([.163,.098,.072])
        ink[y-4:y+h+4, x-4:x+w+4,:3] = np.pad(color, ((4,4),(4,4),(0,0)), mode="edge")
    image.pixels.foreach_set(np.ascontiguousarray(ink[::-1]).ravel())
    image.pack()
