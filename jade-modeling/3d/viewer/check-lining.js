// Offline checks on the actual GLB, using the same skinning as the salon.
import assert from "node:assert/strict";
import {Ray, Vector3} from "three";

function closedShell(meshes, bones) {
  // Blender splits vertices between materials and UV islands. Join the
  // exported coordinates before counting oriented edges of the physical mesh.
  const ids = new Map(), directed = new Set(), triangles = [];
  for (const mesh of meshes) {
    const {index, attributes: a} = mesh.geometry;
    const {material} = mesh;
    assert.ok(!material.transparent && material.opacity === 1 && !material.alphaTest,
      "A panel of the garment is no longer opaque");
    assert.ok(!mesh.morphTargetInfluences?.length, "Unexpected deformer on fixed clothing");
    const vertices = [];
    for (let i = 0; i < a.position.count; i++) {
      const key = new Vector3().fromBufferAttribute(a.position, i).toArray().join(",");
      if (!ids.has(key)) ids.set(key, ids.size);
      const point = mesh.getVertexPosition(i, new Vector3()).applyMatrix4(mesh.matrixWorld);
      const color = a.color;
      if (color?.itemSize === 4) assert.equal(color.getW(i), 1, "See-through vertex");
      for (let c = 0; c < 4; c++) {
        if (a.skinWeight.getComponent(i, c) === 0) continue;
        bones.add(mesh.skeleton.bones[a.skinIndex.getComponent(i, c)]);
      }
      vertices.push({id: ids.get(key), point, mint: color && color.getY(i) > color.getX(i)});
    }
    for (let i = 0; i < index.count; i += 3) {
      const tri = [0,1,2].map(j => vertices[index.getX(i+j)]);
      for (let j = 0; j < 3; j++) {
        const a = tri[j].id, b = tri[(j+1)%3].id;
        assert.notEqual(a, b, "Collapsed edge");
        const edge = a + "/" + b;
        assert.ok(!directed.has(edge), "Duplicate edge or reversed panel on " + mesh.name);
        directed.add(edge);
      }
      triangles.push(tri);
    }
  }
  for (const edge of directed) {
    const [a,b] = edge.split("/");
    assert.ok(directed.has(b + "/" + a), "Open edge on the exported surface");
  }
  return {triangles, euler: ids.size - directed.size / 2 + triangles.length};
}

function coverage(triangles) {
  // A small grid crosses the space between the tops of the two leg rings.
  // The first fabric hit must be the curved mint panel, below the waistband.
  const patch = triangles.filter(tri => tri.some(v => v.point.y > .60) &&
    tri.some(v => v.point.y < .70) && tri.some(v => v.point.x > -.025) && tri.some(v => v.point.x < .010));
  const ray = new Ray(new Vector3(), new Vector3(0, 1, 0));
  const hit = new Vector3();
  let tests = 0;
  for (const [dx,dz] of [[0,0], [0,.5], [0,-.5], [.12,.22], [-.12,-.22]]) {
    ray.direction.set(dx, 1, dz).normalize();
    for (let x = -6; x <= 6; x++) {
      for (let z = -26; z <= 26; z += 2) {
        ray.origin.set((x - 8.25) / 1000 - dx*.032, .61, (z - 5.6) / 1000 - dz*.032);
        let nearest = Infinity, fabric = false;
        for (const [a,b,c] of patch) {
          if (!ray.intersectTriangle(a.point,b.point,c.point,false,hit) || hit.y >= nearest) continue;
          nearest = hit.y;
          fabric = a.mint && b.mint && c.mint;
        }
        assert.ok(fabric && nearest > .63 && nearest < .68, `Missing fabric at ${x}/${z}, slope ${dx}/${dz}`);
        tests++;
      }
    }
  }
  return tests;
}

export function checkLining(scene) {
  const lower = [], skirt = [], bones = new Set();
  scene.traverse(mesh => {
    if (!mesh.isSkinnedMesh) return;
    if (mesh.parent.name === "lowerBody_|_paint") lower.push(mesh);
    if (mesh.parent.name === "skirt_|_paint") skirt.push(mesh);
  });
  assert.equal(lower.length, 2, "Expected painted legs and a continuous sewn panel");
  assert.equal(skirt.length, 2, "Expected an outer skirt and a lining");
  // A hollow shell with one waist opening has Euler characteristic zero.
  assert.equal(closedShell(skirt, bones).euler, 0, "A flat cap closed the lining");
  const rays = coverage(closedShell(lower, bones).triangles);
  const fixed = [...bones, ...lower, ...skirt].map(node => [node,node.matrixWorld.clone()]);
  console.log(rays + " fabric probes, both exported shells closed.");
  return function verifyPose() {
    for (const [node,rest] of fixed) {
      assert.ok(rest.equals(node.matrixWorld), "Unexpected movement below the belt on " + node.name);
    }
  };
}
