import assert from "node:assert/strict";
import test from "node:test";
import { AnimationClip, Group, NumberKeyframeTrack, VectorKeyframeTrack } from "three";
import { createJadeARAnimation, voiceMouthWeights } from "./ar-lite-animation.js";

function specimen() {
  const root = new Group();
  function face(name, targets) {
    const node = new Group();
    node.name = name;
    node.morphTargetDictionary = Object.fromEntries(targets.map((target, i) => [target, i]));
    node.morphTargetInfluences = targets.map(() => 0);
    root.add(node);
    return node.morphTargetInfluences;
  }
  const lid = face("rightLid", ["blinkRight"]);
  const open = face("openLips", ["mouthOpen", "mouthSmile", "mouthFrown", "mouthRound"]);
  const line = face("closedLips", ["mouthRestHide", "mouthSmile", "mouthFrown", "mouthQuietLine"]);
  const idle = new AnimationClip("Idle", 36, [new VectorKeyframeTrack(".position", [0, 36], [0, 0, 0, 0, 0, 0])]);
  const gesture = new AnimationClip("Playful_A", 1.2, [
    new NumberKeyframeTrack("rightLid.morphTargetInfluences", [0, .4, .6, 1.2], [0, 1, 0, 0]),
  ]);
  return { animation:createJadeARAnimation(root, [idle, gesture]), lid, open, line };
}

test("voice uses the native opening curve and the closed plate fades before full aperture", () => {
  assert.deepEqual(voiceMouthWeights(0, .5), {
    opening:0, lineHide:0, openSmile:0, openFrown:0, lineSmile:.5, lineFrown:0,
  });
  const mid = voiceMouthWeights(.5, -.8);
  assert.equal(mid.opening, .47);
  assert.equal(mid.lineHide, 1);
  assert.equal(mid.lineFrown, 0);
  assert.ok(mid.openFrown > .53 && mid.openFrown < .54);
});

test("an accented wink can play during voice, then give way to a held face and return", () => {
  const {animation, lid, open, line} = specimen();
  const play = {clip:"Playful_A", phase:"playing", sequence:1, startedAt:1000, heldFace:{mouth:.6, eyes:[1, .9]}};
  animation.setState({...play, speaking:true, mouthOpen:.5});
  animation.update(1400);
  assert.ok(lid[0] > .99);
  assert.equal(open[0], .47);
  assert.equal(line[0], 1);
  animation.setState({...play, speaking:false});
  animation.update(2300);
  assert.ok(Math.abs(lid[0] - .1) < 1e-8);
  assert.equal(open[0], 0);
  assert.equal(line[1], .6);
  animation.setState({...play, phase:"return", phaseChangedAt:2400});
  animation.update(2510);
  assert.ok(Math.abs(line[1] - .3) < 1e-8);
  animation.update(2630);
  animation.update(2670);
  assert.equal(line[1], 0);
  assert.equal(lid[0], 0);
  animation.dispose();
});

test("a new expression fades only the idle tracks it animates, including on interruption", () => {
  const root = new Group();
  const nodes = ["breath", "head", "fringe"].map(name => {
    const node = new Group();
    node.name = name;
    root.add(node);
    return node;
  });
  const track = (name, value) => new NumberKeyframeTrack(name + ".position[y]", [0, 1], [value, value]);
  const idle = new AnimationClip("Idle", 1, nodes.map(node => track(node.name, 1)));
  const nod = new AnimationClip("Nod", 1, [track("head", 3)]);
  const flick = new AnimationClip("Flick", 1, [track("fringe", 5)]);
  const animation = createJadeARAnimation(root, [idle, nod, flick]);
  const pose = ms => {
    animation.update(ms);
    return nodes.map(node => node.position.y);
  };
  assert.deepEqual(pose(0), [1, 1, 1]);
  animation.setState({clip: "Nod", phase: "playing", sequence: 1, startedAt: 0});
  assert.deepEqual(pose(160), [1, 3, 1]);
  animation.setState({clip: "Flick", phase: "playing", sequence: 2, startedAt: 180});
  assert.deepEqual(pose(180), [1, 3, 1]);
  const [chest, head, fringe] = pose(250);
  assert.equal(chest, 1);
  assert.ok(head > 1 && head < 3);
  assert.ok(Math.abs(fringe - 3) < 1e-8);
  assert.deepEqual(pose(405), [1, 1, 5]);
  animation.setState({phase: "return", phaseChangedAt: 410});
  assert.deepEqual(pose(640), [1, 1, 1]);
  animation.dispose();
});
