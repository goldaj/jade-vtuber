// Offline probe on the deformed glTF, after the same gesture mixer as the phone.
// No decimated proxies, texture reads or collision code in the mobile bundle.
import assert from "node:assert/strict";
import { Box3, Vector3 } from "three";

const normalA = new Vector3(), normalB = new Vector3(), axis = new Vector3();
const edgesA = [new Vector3(), new Vector3(), new Vector3()];
const edgesB = [new Vector3(), new Vector3(), new Vector3()];
function edges(points, into, normal) {
  for (let i = 0; i < 3; i++) into[i].subVectors(points[i], points[(i+1)%3]);
  normal.crossVectors(into[0], into[1]);
}

function separate(a, b, d) {
  const x = d.dot(a[0]), y = d.dot(a[1]), z = d.dot(a[2]);
  const u = d.dot(b[0]), v = d.dot(b[1]), w = d.dot(b[2]);
  return Math.max(x,y,z) < Math.min(u,v,w) || Math.max(u,v,w) < Math.min(x,y,z);
}

// Separating axes for two triangles, including the coplanar case.
function intersect(a, b) {
  edges(a, edgesA, normalA);
  edges(b, edgesB, normalB);
  if (separate(a,b,normalA) || separate(a,b,normalB)) return false;
  for (const p of edgesA) {
    if (separate(a,b,axis.crossVectors(normalA,p))) return false;
    for (const q of edgesB) if (separate(a,b,axis.crossVectors(p,q))) return false;
  }
  for (const q of edgesB) if (separate(a,b,axis.crossVectors(normalB,q))) return false;
  return true;
}

function tree(faces) {
  if (faces.length === 1) return faces[0];
  const box = new Box3();
  for (const face of faces) box.union(face.box);
  const {x,y,z} = box.getSize(new Vector3());
  const dim = x > y && x > z ? "x" : y > z ? "y" : "z";
  const mid = faces.length >> 1;
  faces.sort((a,b) => a.box.min[dim] - b.box.min[dim]);
  return {box, left:tree(faces.slice(0,mid)), right: tree(faces.slice(mid))};
}

function refit(node) {
  if (node.points) return node.box.setFromPoints(node.points);
  return node.box.copy(refit(node.left)).union(refit(node.right));
}

function crosses(a,b) {
  if (!a.box.intersectsBox(b.box)) return false;
  if (a.points && b.points) return intersect(a.points,b.points) ? [a,b] : false;
  if (!a.points && (b.points || a.box.max.y - a.box.min.y > b.box.max.y - b.box.min.y)) {
    return crosses(a.left,b) || crosses(a.right,b);
  }
  return crosses(a,b.left) || crosses(a,b.right);
}

function surface(meshes) {
  const sources = [], faces = [];
  for (const mesh of meshes) {
    const {index, attributes} = mesh.geometry;
    const points = Array.from({length: attributes.position.count}, (_,i) => {
      const p = mesh.getVertexPosition(i,new Vector3()).applyMatrix4(mesh.matrixWorld);
      sources.push({mesh, i, p});
      return p;
    });
    for (let i=0; i<index.count; i+=3) {
      const row = [points[index.getX(i)],points[index.getX(i+1)],points[index.getX(i+2)]];
      faces.push({name:mesh.name, id:i/3, points:row, box:new Box3().setFromPoints(row)});
    }
  }
  assert.ok(faces.length, "Empty surface");
  const root = tree(faces);
  return function pose() {
    for (const {mesh,i,p} of sources) mesh.getVertexPosition(i,p).applyMatrix4(mesh.matrixWorld);
    refit(root);
    return root;
  };
}

export function drapeProbe(scene) {
  const hair = [], cloth = [], arms = [], skirt = [], lower = [];
  scene.traverse(mesh => {
    if (!mesh.isSkinnedMesh) return;
    if (mesh.morphTargetDictionary?.breathRibs !== undefined) cloth.push(mesh);
    if (/^hair(?:[LR]|Back)_\|_paint$/.test(mesh.name)) hair.push(mesh);
    if (/^upperArm[LR]_\|_paint$/.test(mesh.parent.name)) arms.push(mesh);
    if (mesh.parent.name === "skirt_|_paint") skirt.push(mesh);
    if (mesh.parent.name === "lowerBody_|_paint") lower.push(mesh);
  });
  assert.equal(hair.length,3, "Missing the two draped locks or the back of the hair");
  assert.equal(arms.length,4, "Expected skin and paint for both arms including fingers");
  assert.equal(skirt.length,2, "Expected the outer panel and the lining");
  // checkLining verifies that all their influences stay fixed in every pose.
  // Intersect these two full-resolution surfaces just once at rest.
  const skirtPose = surface(skirt);
  assert.ok(!crosses(skirtPose(), surface(lower)()), "The lining cuts into the sewn garment or legs");
  const checks = [[surface(hair),surface(cloth)],[surface(arms),skirtPose]];
  return ms => {
    for (const [left, right] of checks) {
      const contact = crosses(left(),right());
      if (!contact) continue;
      const [a,b] = contact;
      const corners = a.points.map(p => p.toArray().map(x => Math.round(x*1000)));
      assert.fail(`At ${ms.toFixed(1)} ms, ${a.name} triangle ${a.id} (${corners.join("/")} mm) crosses ` +
        `${b.name} triangle ${b.id}`);
    }
  };
}
