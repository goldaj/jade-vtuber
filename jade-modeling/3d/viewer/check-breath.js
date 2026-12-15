// Play the delivered asset through the salon's mixer. No GPU is necessary
// here: the browser test covers the actual texture decode and projection.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { Vector3 } from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { createJadeARAnimation } from "./ar-lite-animation.js";

globalThis.self = globalThis;
globalThis.ProgressEvent ??= class {};
globalThis.createImageBitmap = async () => ({width: 1, height: 1, close() {}});
const data = await readFile(process.argv[2] ?? new URL("../model/jade.glb", import.meta.url));
const bytes = data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength);
const {scene, animations} = await new GLTFLoader().parseAsync(bytes, "");
scene.updateMatrixWorld(true);

const hips = scene.getObjectByName("hips");
const chest = scene.getObjectByName("chest");
const neck = scene.getObjectByName("neck");
const head = scene.getObjectByName("head");
const planted = hips.matrixWorld.clone();
const skirt = scene.getObjectByName("skirt");
const restingSkirt = skirt.matrixWorld.clone();
const contacts = [];
const cloth = [];
const point = new Vector3();

function position({mesh, index}) {
  return mesh.getVertexPosition(index, point).applyMatrix4(mesh.matrixWorld);
}

scene.traverse(mesh => {
  if (!mesh.isSkinnedMesh) return;
  const torso = mesh.morphTargetDictionary?.breathRibs !== undefined;
  const vertices = mesh.geometry.attributes.position;
  for (let index = 0; index < vertices.count; index++) {
    if (!torso && vertices.getY(index) > .003) continue;
    const vertex = {mesh, index};
    vertex.rest = position(vertex).clone();
    if (torso) cloth.push(vertex);
    if (vertex.rest.y < .003) contacts.push(vertex);
  }
});
assert.ok(contacts.some(v => v.rest.x < 0) && contacts.some(v => v.rest.x > 0), "Both shoes must touch the ground");
assert.ok(cloth.length, "Missing the breathing garment");
const front = cloth.filter(v => Math.abs(v.rest.x) < .006 && v.rest.z > 0);
const sternum = front.reduce((best, v) => Math.abs(v.rest.y - .9) < Math.abs(best.rest.y - .9) ? v : best);
const belt = cloth.filter(v => v.rest.y < .802);
assert.ok(belt.length, "Missing the attachment at the waistband");

const player = createJadeARAnimation(scene, animations);
const loop = animations.find(c => c.name === "Idle");
assert.equal(loop.duration, 36, "Keep the complete r21 idle loop");
const fps = 30;
const frames = loop.duration * fps;
const history = [];
let slip = 0;
function measure(ms) {
  player.update(ms);
  scene.updateMatrixWorld(true);
  assert.ok(hips.matrixWorld.equals(planted), "Pelvis moved relative to the anchor");
  assert.ok(skirt.matrixWorld.equals(restingSkirt), "The skirt moved relative to the hips");
  for (const v of contacts) slip = Math.max(slip, position(v).distanceTo(v.rest));
  for (const v of belt) assert.ok(position(v).distanceTo(v.rest) < .00001, "The belt followed the breath");
  const mesh = sternum.mesh;
  const weight = key => mesh.morphTargetInfluences[mesh.morphTargetDictionary[key]];
  const rib = position(sternum);
  return [weight("breathAbdomen"), weight("breathRibs"), weight("breathShoulders"),
    rib.y, rib.z, chest.position.y, neck.matrixWorld.elements[13],
    neck.matrixWorld.elements[14], head.matrixWorld.elements[13]];
}

for (let frame = 0; frame <= frames; frame++) history.push(measure(1000 * frame / fps));
const excursion = column => {
  const values = history.map(row => row[column]);
  return 1000 * (Math.max(...values) - Math.min(...values));
};
for (let i = 0; i < history[0].length; i++) {
  assert.ok(Math.abs(history[0][i] - history.at(-1)[i]) < 1e-6, "Loop jump");
  const arrival = history.at(-1)[i] - history.at(-2)[i];
  const departure = history[1][i] - history[0][i];
  assert.ok(Math.abs(arrival - departure) < .003, "Abrupt reversal at the seam");
}
const peaks = [0, 1, 2, 6].map(column => {
  const values = history.map(row => row[column]);
  return values.flatMap((v, i) => v > values[i-1] && v >= values[i+1] ? [i] : []);
});
assert.ok(peaks.every(layer => layer.length === 7), "Lost a breath in the 36-second loop");
for (let i = 0; i < peaks[0].length; i++) {
  assert.ok(peaks[0][i] < peaks[1][i] && peaks[1][i] < peaks[2][i] && peaks[2][i] < peaks[3][i],
    "Respiratory phases collapsed");
}
for (const column of [3, 4]) {
  assert.ok(excursion(column) > 3 && excursion(column) < 9, "Check the lift and expansion of the blouse");
}
assert.ok(excursion(8) > .5 && excursion(8) < 2.5, "Head bob outside the resting range");

// Match every frame of a second cycle against the first, including speech,
// interrupted gestures and a return across the loop boundary.
const gestures = animations.filter(c => c !== loop);
assert.equal(gestures.length, 20, "Exercise all r21 gestures");
for (let frame = 0; frame <= frames + 15; frame++) {
  const ms = (frames + frame) * 1000 / fps;
  const sequence = Math.floor(frame / 54);
  const phase = frame % 54;
  if (phase === 0 && sequence < gestures.length) {
    player.setState({clip: gestures[sequence].name, phase: "playing", sequence, startedAt: ms,
      speaking: true, mouthOpen: .55});
  } else if ((phase === 35 && sequence % 2 === 0) || frame === frames) {
    player.setState({phase: "return", phaseChangedAt: ms, sequence});
  }
  const pose = measure(ms);
  const reference = history[frame % frames];
  for (let i = 0; i < reference.length - 1; i++) {
    assert.ok(Math.abs(reference[i] - pose[i]) < 1e-6, "An accent interrupted the breath");
  }
}
player.dispose();
assert.ok(slip < .00001, "A sole left its initial position");
console.log(`${contacts.length} sole vertices, drift ${(1000*slip).toFixed(6)} mm. ` +
  `Sternum up ${excursion(3).toFixed(2)} mm, forward ${excursion(4).toFixed(2)} mm. ` +
  `Head lift ${excursion(8).toFixed(2)} mm. Seven breaths, ${gestures.length} gestures.`);
