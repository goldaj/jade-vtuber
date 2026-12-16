"""Audit the *rest pose* of the packed .blend with Blender in background mode.

For every selectable sweep, check the two caps, watertight topology, contact
with the head or another lock, non-neighbour self-intersections and the root
centre from 96 exterior viewpoints. Deliberate overlaps between layers are
necessary. This test complements the animated GLB and visual reviews.
"""

from collections import Counter, defaultdict
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def check_backing(mesh, by_vertex):
    """The clipped, folded fringe support should be one closed shell."""
    faces = [tuple(f.vertices) for f in mesh.loop_triangles if by_vertex[f.vertices[0]] is None]
    directed = Counter((tri[i], tri[(i+1)%3]) for tri in faces for i in range(3))
    if not directed or any(n != 1 or directed[b,a] != 1 for (a,b),n in directed.items()):
        raise ValueError("Fringe backing: open cell, duplicated edge or reversed return")
    vertices = {v for f in faces for v in f}
    if len(vertices) - len(directed)//2 + len(faces) != 2:
        raise ValueError("Fringe backing: unexpected topology")
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], faces, all_triangles=True)
    for i,j in tree.overlap(tree):
        if i < j and set(faces[i]).isdisjoint(faces[j]):
            raise ValueError(f"Fringe backing: intersecting triangles {i} and {j}")


def surfaces():
    points, faces, labels = [], [], []
    caps, edges = defaultdict(list), defaultdict(Counter)
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith(
            ("hair", "fringe", "Calotte", "head | paint", "ear.")
        ):
            continue
        mesh = obj.data
        start = len(points)
        ids = {group.index: group.name for group in obj.vertex_groups
               if group.name.startswith(("Lock ", "Tip ", "Pinna"))}
        by_vertex = []
        for vertex in mesh.vertices:
            names = [ids[g.group] for g in vertex.groups if g.group in ids]
            if len(names) > 1:
                raise ValueError(f"{obj.name}: overlapping selection sets at {vertex.index}")
            by_vertex.append((obj.name, names[0]) if names else None)
            points.append(obj.matrix_world @ vertex.co)
        for polygon in mesh.polygons:
            key = by_vertex[polygon.vertices[0]]
            if any(by_vertex[i] != key for i in polygon.vertices):
                raise ValueError(f"{obj.name}: selection cuts polygon {polygon.index}")
            if key:
                edges[key].update(polygon.edge_keys)
                if len(polygon.vertices) > 4:
                    caps[key].append([start + i for i in polygon.vertices])
        mesh.calc_loop_triangles()
        if obj.name == "fringe | paint":
            check_backing(mesh, by_vertex)
        for triangle in mesh.loop_triangles:
            faces.append(tuple(start + i for i in triangle.vertices))
            labels.append(by_vertex[triangle.vertices[0]])
    return points, faces, labels, caps, edges


def check():
    points, faces, labels, caps, edges = surfaces()
    if not edges:
        raise ValueError("No swept locks. Load model/jade.blend before running this check.")
    tree = BVHTree.FromPolygons(points, faces, all_triangles=True)
    contacts = set()
    crossed = set()
    for i, j in tree.overlap(tree):
        if i >= j:
            continue
        if labels[i] != labels[j]:
            contacts.update((labels[i], labels[j]))
        elif labels[i] and set(faces[i]).isdisjoint(faces[j]):
            crossed.add(labels[i])
    directions = [
        Vector((math.sin(a)*math.cos(p), -math.cos(a)*math.cos(p), math.sin(p)))
        for p in (-.35, 0, .4, .75)
        for a in (i*math.tau/24 for i in range(24))
    ]
    failed = []
    for key, counts in edges.items():
        name = " / ".join(key)
        if len(caps[key]) != 2 or set(counts.values()) != {2}:
            failed.append(f"{name}: open or non-manifold")
            continue
        if key in crossed:
            failed.append(f"{name}: self-intersection")
        if key not in contacts:
            failed.append(f"{name}: detached")
        # Guides are exported from their root to the free end. The first
        # ring may have reversed winding so order by minimum vertex index.
        root = min(caps[key], key=min)
        center = sum((points[vi] for vi in root), Vector()) / len(root)
        for direction in directions:
            hit = tree.ray_cast(center + 1.6*direction, -direction, 1.601)[0]
            if hit is not None and (hit - center).length < .00014:
                failed.append(f"{name}: root centre visible")
                break
    if failed:
        raise ValueError("\n".join(failed))
    print(f"{len(edges)} closed pieces, {len(faces)} test triangles, {len(directions)} directions")


if __name__ == "__main__":
    check()
