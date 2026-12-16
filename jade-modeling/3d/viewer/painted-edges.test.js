import assert from "node:assert/strict";
import test from "node:test";

import {BoxGeometry, Group, Mesh, MeshBasicMaterial, ShaderLib, SkinnedMesh, Texture} from "three";
import {applyPaintedEdges, tunePaint} from "./painted-edges.js";

test("the fringe keeps its paint without changing the ink on a shared sleeve", () => {
  const root = new Group();
  const texture = new Texture();
  const shared = new MeshBasicMaterial({name:"Jade | frange et membres", map:texture});
  const geometry = new BoxGeometry();
  const sleeve = new SkinnedMesh(geometry, shared);
  const bang = new SkinnedMesh(geometry, shared);
  const other = new SkinnedMesh(geometry, shared);
  bang.morphTargetDictionary = other.morphTargetDictionary = {fringeFlexQuick:0};
  root.add(bang, sleeve, other);
  const original = shared.onBeforeCompile;

  applyPaintedEdges(root);
  assert.equal(sleeve.material, shared);
  assert.notEqual(bang.material, shared);
  assert.equal(bang.material, other.material);
  assert.equal(bang.material.map, texture);
  assert.equal(bang.material.onBeforeCompile, original);
  assert.notEqual(sleeve.material.onBeforeCompile, original);
  assert.equal(root.children.length, 3);

  // Check injection points against the actual installed Three revision.
  const source = {...ShaderLib.basic};
  shared.onBeforeCompile(source);
  assert.match(source.vertexShader, /jadeFacing = dot\(normalize\(transformedNormal\)/);
  assert.match(source.fragmentShader, /fwidth\(jadeFacing\)/);
  assert.ok(source.fragmentShader.indexOf("fwidth(jadeFacing)") > source.fragmentShader.indexOf("colorspace_fragment"));
  const fallback = {vertexShader:"opaque", fragmentShader:"opaque"};
  shared.onBeforeCompile(fallback);
  assert.deepEqual(fallback, {vertexShader:"opaque", fragmentShader:"opaque"});
});

test("never add a second silhouette to the jaw, the cutout lashes or a transparent return", () => {
  const root = new Group();
  const box = new BoxGeometry();
  const noNormals = box.clone();
  noNormals.deleteAttribute("normal");
  const materials = [{name:"Jade | peau continue"}, {alphaTest:.5}, {transparent:true}, {}, {}]
    .map(options => new MeshBasicMaterial(options));
  root.add(...materials.map((mat,i) => i === 4 ? new Mesh(box,mat) : new SkinnedMesh(i === 3 ? noNormals : box,mat)));
  const before = materials.map(mat => mat.onBeforeCompile);
  applyPaintedEdges(root);
  materials.forEach((mat,i) => {
    assert.equal(root.children[i].material, mat);
    assert.equal(mat.onBeforeCompile, before[i]);
  });
});

test("keep distinct paint programs and cap filtering even without the extension", () => {
  for (const limit of [0,1,2,16]) {
    const map = new Texture();
    const plain = new MeshBasicMaterial({map});
    const rim = plain.clone();
    const root = new Group();
    root.add(new SkinnedMesh(new BoxGeometry(),rim));
    applyPaintedEdges(root);
    tunePaint(new Set([rim,plain]), limit);
    assert.equal(map.anisotropy, limit >= 2 ? 2 : 1);
    assert.equal(rim.map,plain.map);
    assert.notEqual(plain.customProgramCacheKey(),rim.customProgramCacheKey());
    for (const mat of [plain,rim]) {
      const shader = {...ShaderLib.basic};
      mat.onBeforeCompile(shader);
      assert.match(shader.fragmentShader, /texture2D\( map, vMapUv, -0\.25 \)/);
      assert.equal(shader.fragmentShader.includes("jadeFacing"), mat === rim);
      assert.doesNotMatch(shader.fragmentShader,/#include <map_fragment>/);
    }
    root.children[0].geometry.dispose();
    map.dispose();
    rim.dispose();
    plain.dispose();
  }
});
