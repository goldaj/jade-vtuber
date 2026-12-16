"""Blender check on the actual editable surfaces, before triangulation on export.

Run in background with model/jade.blend open. A pump continues the leg.
The folded ribbon and buckle are separate volumes sewn into that surface.
Do not treat their intentional contacts like a self-crossing hand or a
loose piece of trim. The animated arm/cloth test runs in check-drape.js.
"""
from collections import Counter

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def islands(mesh):
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        if any(not e.is_manifold or not e.is_contiguous for e in bm.edges):
            raise ValueError(f"{mesh.name}: boundary or inconsistent winding")
        groups = np.full(len(mesh.vertices), -1)
        count = 0
        for v in bm.verts:
            if groups[v.index] != -1:
                continue
            todo = [v]
            groups[v.index] = count
            while todo:
                vertex = todo.pop()
                for edge in vertex.link_edges:
                    other = edge.other_vert(vertex)
                    if groups[other.index] == -1:
                        groups[other.index] = count
                        todo.append(other)
            count += 1
        return count, groups
    finally:
        bm.free()


def check(name, expected):
    ob = bpy.data.objects[name+" | paint"]
    m = ob.data
    m.calc_loop_triangles()
    vertices = [ob.matrix_world @ v.co for v in m.vertices]
    faces = [tuple(f.vertices) for f in m.loop_triangles]
    count, group = islands(m)
    if count != expected:
        raise ValueError(f"{name}: {count} volumes instead of {expected}")
    ids = group[np.asarray(faces)[:,0]]
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
    links = [set() for _ in range(count)]
    for i, j in tree.overlap(tree):
        if i >= j:
            continue
        a, b = ids[i], ids[j]
        if a != b:
            links[a].add(b)
            links[b].add(a)
        elif set(faces[i]).isdisjoint(faces[j]):
            raise ValueError(f"{name}: volume {a}, triangles {i} and {j} cross")
    # Positive signed volume for every island, including the buckle pin.
    v = np.asarray(vertices)
    for k in range(count):
        tri = np.asarray(faces)[ids==k]
        origin = v[tri[0,0]]
        p,q,r = (v[tri[:,column]]-origin for column in range(3))
        if np.einsum("ij,ij->",p,np.cross(q,r)) <= 0:
            raise ValueError(f"{name}: volume {k} faces inward")
    # Each piece of trim must touch the actual shoe or a part sewn into it.
    todo = [Counter(group).most_common(1)[0][0]]
    reached = set(todo)
    while todo:
        others = links[todo.pop()] - reached
        todo.extend(others)
        reached.update(others)
    if len(reached) != count:
        raise ValueError(f"{name}: detached islands {set(range(count))-reached}")
    print(f"{name}: {count} closed volumes, {len(faces)} triangles")
    return tree, vertices


def main():
    skirt, _ = check("skirt",1)
    for side in ("L","R"):
        check("upperLeg."+side,8)
        arm, points = check("upperArm."+side,1)
        if skirt.overlap(arm):
            raise ValueError(f"Arm {side} intersects the skirt at rest")
        gap = min(skirt.find_nearest(v)[3] for v in points)
        print(f"Arm {side}: closest sampled vertex {gap*1000:.2f} mm from fabric")


if __name__ == "__main__":
    main()
