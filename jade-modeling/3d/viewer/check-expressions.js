// Exercise the exported weights in the salon's real mixer, with the same
// held faces as avatar.js. The captures supply the visual part of this test.
import assert from "node:assert/strict";
import { createJadeARAnimation } from "./ar-lite-animation.js";

export function checkExpressions(scene, clips, definitions) {
  const groups = new Map();
  scene.traverse(mesh => {
    const names = mesh.morphTargetDictionary;
    for (const [key, index] of Object.entries(names ?? {})) {
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(() => mesh.morphTargetInfluences[index]);
    }
  });
  const values = key => {
    assert.ok(groups.has(key), "Missing control " + key);
    return groups.get(key).map(read => read());
  };
  const near = (key, target) => {
    for (const value of values(key)) {
      assert.ok(Math.abs(value - target) < .0001, key + ": " + value + " != " + target);
    }
  };
  const facial = Array.from(groups.keys()).filter(name => /^(mouth|blink|gaze|iris|lid|tear|refusal)/.test(name));
  const actions = definitions.filter(clip => clip.name !== "Idle");
  const player = createJadeARAnimation(scene, clips, definitions);
  const base = scene.getObjectByName("hips").matrixWorld.clone();
  function sample(now) {
    player.update(now);
    scene.updateMatrixWorld(true);
    assert.ok(scene.getObjectByName("hips").matrixWorld.equals(base));
    for (const name of facial) for (const value of values(name)) {
      assert.ok(value >= -1e-5 && value <= 1.00001, name + " invalid at " + now + ": " + value);
    }
  }

  sample(0);
  for (const [i, {name, extras}] of actions.entries()) {
    const {heldFace} = extras;
    assert.ok(heldFace?.eyes && heldFace?.brows, name + ": missing held expression");
    const start = 36000 * i;
    const state = {clip: name, phase: "playing", sequence: i + 1, startedAt: start, heldFace};
    player.setState(state);
    sample(start + 400);
    if (name === "Playful_A") {
      near("blinkRight", 1);
      near("blinkLeft", 0);
      assert.ok(Math.max(...values("mouthSmile")) > .39);
    }
    if (name === "Angry_B") {
      assert.ok(Math.max(...values("mouthFrown")) > .89);
      assert.ok(values("refusalLeft")[0] > .3);
    }
    player.setState({...state, speaking: true, mouthOpen: 1});
    sample(start + 480);
    if (name === "Playful_A") assert.ok(Math.abs(Math.max(...values("mouthSmile")) - .26) < .001);
    if (name === "Angry_B") assert.ok(Math.abs(Math.max(...values("mouthFrown")) - .66) < .001);
    // Sustained speech with alternating rests, sampled through the handoff.
    for (let frame = 15; frame < 88; frame++) {
      const mouthOpen = Math.sin(frame * .35) ** 2;
      player.setState({...state, speaking: true, mouthOpen});
      sample(start + 1000 * frame / 30);
    }
    player.setState({...state, speaking: true, mouthOpen: 0});
    sample(start + 3000);
    near("mouthOpen", 0);
    near("mouthRestHide", 0);
    if (name.startsWith("Surprised_")) {
      near("irisSmall", 1);
      near("lidWideLeft", 1);
      near("lidWideRight", 1);
      near("mouthQuietLine", 1);
    }
    if (name === "Sad_B") near("tearGlint", .72);
    if (name.startsWith("Angry_")) {
      near("refusalLeft", heldFace.lidTension[0] * heldFace.eyes[0]);
      near("refusalRight", heldFace.lidTension[1] * heldFace.eyes[1]);
    }
    for (const [side, index] of [["Left", 0], ["Right", 1]]) {
      near("blink" + side, Math.max(0, 1 - heldFace.eyes[index]));
    }

    sample(start + 3467);
    near("blinkLeft", 1);
    near("blinkRight", 1);
    for (const name of ["refusalLeft", "refusalRight", "irisSmall", "lidWideLeft", "lidWideRight", "tearGlint"]) {
      near(name, 0);
    }
    player.setState({phase: "return", phaseChangedAt: start + 3630});
    sample(start + 3780);
    sample(start + 3950);
    for (const key of facial) near(key, 0);
  }
  player.dispose();
  console.log(actions.length + " accents, syllables, sustained poses, complete blinks and returns checked.");
}
