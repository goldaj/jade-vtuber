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
  const open = face("openLips", ["mouthOpen", "mouthSmile", "mouthFrown", "mouthRound",
    "mouthSealSmile", "mouthSealFrown", "mouthSealQuiet", "mouthGather"]);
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

test("the open arc follows the closing stroke until it takes over in every expression", () => {
  const {animation, open, line} = specimen();
  let time = 0;
  for (const mouthForm of [-1, -.65, 0, .4, 1]) {
    for (const [mouthOpen, height, hidden] of [
      [0, 0, 0], [.015, .0116, 1/6], [.045, .0348, .5], [.09, .0696, 1],
      [.12, .0928, 1], [.15, .116, 1], [.25, .205, 1], [.5, .47, 1], [1, 1, 1],
    ]) {
      animation.setState({clip:"Idle", phase:"idle", sequence:0, speaking:true, mouthOpen, mouthForm});
      animation.update(time += 50);
      assert.ok(Math.abs(open[0] - height) < 1e-6);
      assert.ok(Math.abs(line[0] - hidden) < 1e-6);
      assert.equal(line[1], open[4]);
      assert.equal(line[2], open[5]);
      assert.equal(line[3], open[6]);
      assert.ok(Math.abs(line[1] - line[2] - mouthForm*(1-hidden)) < 1e-6);
      if (mouthOpen === .25) assert.ok(open[7] > .94 && open[7] <= 1);
      if (mouthOpen === 0 || mouthOpen === 1) assert.equal(open[7], 0);
    }
  }
  animation.setState({clip:"Idle", phase:"idle", sequence:0, speaking:false});
  animation.update(time + 120);
  assert.ok([...line,...open].every(weight => weight === 0));
  animation.dispose();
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

test("voluntary head and shoulder offsets return exactly to the mixer pose", () => {
  const root = new Group();
  const head = new Group(), chest = new Group();
  head.name = "head"; chest.name = "chest";
  chest.add(head); root.add(chest);
  const animation = createJadeARAnimation(root, [new AnimationClip("Idle", 2, [])]);
  const neutral = head.quaternion.clone();
  animation.setState({clip:"Idle", voluntary:{yaw:7, pitch:-5, roll:2, lean:1}});
  animation.update(0);
  const tilted = head.quaternion.clone();
  assert.ok(tilted.angleTo(neutral) > .1 && chest.quaternion.angleTo(neutral) > .025);
  for (let frame=1; frame<10; frame++) animation.update(frame * 50);
  assert.ok(head.quaternion.angleTo(tilted) < .000001);
  animation.setState({clip:"Idle"});
  animation.update(550);
  assert.ok(head.quaternion.angleTo(neutral) < .000001 && chest.quaternion.angleTo(neutral) < .000001);
  animation.dispose();
});
