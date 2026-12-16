import assert from "node:assert/strict";
import test from "node:test";
import {BoxGeometry, Group, MeshBasicMaterial, ShaderLib, SkinnedMesh, Texture} from "three";
import {paintPortrait} from "./portrait-brush.js";

function part(root,name,mat,morphs={}) {
  const mesh = new SkinnedMesh(new BoxGeometry(),mat);
  mesh.name = name + "_|_paint";
  mesh.morphTargetDictionary = morphs;
  root.add(mesh);
  return mesh;
}

test("draw the iris, physical lid and brow in order, preserving the atlas and lip contact", () => {
  const root = new Group();
  const mat = new MeshBasicMaterial({name:"Jade | iris, paupières et lèvres",alphaTest:.38,map:new Texture()});
  const mouth = part(root,"mouth",mat);
  const brow = part(root,"browR",mat);
  const left = part(root,"lidL",mat,{blinkLeft:0});
  const right = part(root,"lidR",mat,{blinkRight:0});
  const iris = part(root,"irisL",mat);
  const other = part(root,"lidR",mat,{blinkRight:1});
  paintPortrait(root);
  assert.deepEqual([iris.renderOrder,left.renderOrder,brow.renderOrder],[1,2,3]);
  assert.equal(iris.material,brow.material);
  assert.equal(left.material,right.material);
  assert.equal(iris.material.depthWrite,false);
  assert.equal(left.material.depthWrite,true);
  for (const mesh of [iris,brow,right,left]) {
    assert.equal(mesh.material.map,mat.map);
    assert.ok(mesh.material.transparent && mesh.material.forceSinglePass);
  }
  assert.equal(mouth.material,mat);
  assert.equal(other.material,mat);
  assert.equal(mat.alphaTest,.38);
  assert.equal(mat.transparent,false);
  const source = {...ShaderLib.basic};
  left.material.onBeforeCompile(source);
  assert.match(source.vertexShader,/morphTargetInfluences\[0\]/);
  assert.match(source.fragmentShader,/step\(\.38, jadeA\), jadeClosed/);
});

test("only the lower face receives the pearl edge, never the neck or eyes", () => {
  const root = new Group();
  const mat = new MeshBasicMaterial({name:"Jade | peau continue",map:new Texture()});
  const neck = part(root,"neck",mat);
  const face = part(root,"head",mat);
  paintPortrait(root);
  assert.equal(neck.material,mat);
  assert.notEqual(face.material,mat);
  assert.equal(face.material.map,neck.material.map);
  const source = {...ShaderLib.basic};
  face.material.onBeforeCompile(source);
  assert.match(source.vertexShader,/position.y/);
  assert.match(source.fragmentShader,/fwidth\(jadeProfile.x\)/);
  assert.match(source.fragmentShader,/glint\*jadeProfile.y/);
});
