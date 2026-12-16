import { AnimationClip, AnimationMixer, LoopOnce, PropertyBinding, Quaternion, Vector3 } from "three";

const FADE_IN_MS = 140;
const FADE_OUT_MS = 220;
const clamp = (x, min = 0, max = 1) => Math.min(max, Math.max(min, x));
const localTime = (value, fallback) => Number.isFinite(value) ? value : fallback;

function ease(value) {
  const t = clamp(value);
  return t * t * (3 - 2 * t);
}

const mouthCurve = [[0, 0], [.15, .116], [.25, .205], [.5, .47], [.75, .73], [1, 1]];
// One authored, reproducible cycle on the standing breath clock. Avoid a
// metronomic blink or a random timer firing in the middle of the wink.
const blinkStarts = [3390, 7520, 13240, 16420, 16910, 22260, 26450, 32210];

function standingBlink(elapsed) {
  const t = elapsed % 36000;
  for (const start of blinkStarts) {
    const age = t - start;
    if (age >= 0 && age < 235) return ease(age / 70) * (1 - ease((age - 105) / 130));
  }
  return 0;
}

function mouthSample(value, source, target) {
  const i = mouthCurve.findIndex((point, index) => index > 0 && value <= point[source]);
  const from = mouthCurve[i - 1];
  const to = mouthCurve[i];
  return from[target] + (to[target] - from[target]) * (value - from[source]) / (to[source] - from[source]);
}

// Same envelope as motion/retarget.py. A very round silent accent is
// already narrow, so it leaves the intermediate contraction out.
function mouthGather(aperture, round) {
  return ease((aperture - .055) / .225) * (1 - ease((aperture - .35) / .65)) * (1 - round);
}

// Matches the two plates in motion/retarget.py: the open painting needs both
// jaw height and corner travel, and the closed line retreats as the jaw opens.
export function voiceMouthWeights(opening, form) {
  const aperture = clamp(opening);
  const lineHide = clamp(aperture / .09);
  const corners = aperture * (1.68 - .68 * aperture);
  const smile = clamp(form);
  const frown = clamp(-form);
  return {
    opening: mouthSample(aperture, 0, 1),
    lineHide,
    openSmile: smile * corners,
    openFrown: frown * corners,
    lineSmile: smile * (1 - lineHide),
    lineFrown: frown * (1 - lineHide),
  };
}

function createFace(root) {
  const patches = [];
  const eyes = [[], []];
  const mouths = {};
  const head = root.getObjectByName("head");
  let tear;
  if (head) {
    const scale = head.scale.clone();
    patches.push({ restore() { head.scale.copy(scale); }, save() { scale.copy(head.scale); } });
  }
  const turn = new Quaternion();

  function morphs(mesh) {
    const weights = mesh.morphTargetInfluences;
    const indices = mesh.morphTargetDictionary;
    const base = weights.slice();
    patches.push({
      restore() { base.forEach((value, i) => { weights[i] = value; }); },
      save() { weights.forEach((value, i) => { base[i] = value; }); },
    });
    return {
      read(name) { return weights[indices[name]] ?? 0; },
      write(name, value) { if (name in indices) weights[indices[name]] = value; },
    };
  }

  root.traverse(mesh => {
    const indices = mesh.morphTargetDictionary;
    if (!indices) return;
    if ("blinkLeft" in indices) eyes[0].push(morphs(mesh));
    if ("blinkRight" in indices) eyes[1].push(morphs(mesh));
    if ("mouthOpen" in indices) mouths.open = morphs(mesh);
    if ("mouthRestHide" in indices) mouths.line = morphs(mesh);
    if ("tearGlint" in indices) tear = morphs(mesh);
  });

  function joint(name) {
    const node = root.getObjectByName(PropertyBinding.sanitizeNodeName(name));
    if (!node) return null;
    const position = node.position.clone();
    const orientation = node.quaternion.clone();
    const parentInverse = node.parent.getWorldQuaternion(new Quaternion()).invert();
    const axis = new Vector3(0, 0, 1).applyQuaternion(parentInverse);
    const up = new Vector3(0, 1, 0).applyQuaternion(parentInverse);
    patches.push({
      restore() { node.position.copy(position); node.quaternion.copy(orientation); },
      save() { position.copy(node.position); orientation.copy(node.quaternion); },
    });
    return (offset, degrees) => {
      node.position.addScaledVector(up, offset);
      node.quaternion.premultiply(turn.setFromAxisAngle(axis, degrees * Math.PI / 180));
    };
  }

  const brows = [joint("brow.L"), joint("brow.R")];
  const ears = [joint("ear.L"), joint("ear.R")];
  const readHeld = (face, channel, side, rest = 0) => face?.[channel]?.[side] ?? rest;

  function apply(held, speaking, elapsed, gestureWeight, gaze) {
    for (const patch of patches) patch.save();
    const heldSum = (channel, side, rest = 0) => held.reduce((sum, {face, weight}) =>
      sum + (readHeld(face, channel, side, rest) - rest) * weight, 0);
    const detail = key => held.reduce((sum, {details, weight}) => sum + (details?.[key] ?? 0) * weight, 0);
    head?.scale.multiplyScalar(1 + .036 * detail("depth"));
    // Independent closing and reopening of the original r21 iris/lid pairs.
    const blink = standingBlink(elapsed) * (1 - gestureWeight);
    for (const side of [0, 1]) {
      const blinkName = side === 0 ? "blinkLeft" : "blinkRight";
      const tension = side === 0 ? "refusalLeft" : "refusalRight";
      const closure = clamp(-heldSum("eyes", side, 1));
      const gap = (1 - blink) * (1 - closure);
      const aperture = gap * ease((gap - .05) / .20);
      const tensionHeld = heldSum("lidTension", side);
      const wide = detail("wide");
      for (const eye of eyes[side]) {
        const remaining = 1 - eye.read(blinkName);
        eye.write(blinkName, 1 - remaining * aperture);
        // The GLB already includes the gesture's aperture. Only the held
        // contribution is new. A blink must shut *both* lid surfaces.
        eye.write(tension, clamp(eye.read(tension) + tensionHeld * remaining, 0, remaining) * aperture);
        const lift = side === 0 ? "lidWideLeft" : "lidWideRight";
        const visible = ease((aperture - .08) / .65);
        if (gaze) {
          // A blink still fully covers the iris. Authored gaze mixes with
          // automatic attention, while a voluntary look can override both.
          const show = ease((remaining * aperture - .14) / .64);
          const mix = (name, value) => eye.write(name, show *
            ((1 - gaze.weight) * eye.read(name) + gaze.weight * clamp(value)));
          mix("gazeLeft", -gaze.x);
          mix("gazeRight", gaze.x);
          mix("gazeUp", gaze.y);
          mix("gazeDown", -gaze.y);
        }
        eye.write("irisSmall", clamp(eye.read("irisSmall") + wide) * visible);
        eye.write(lift, clamp(eye.read(lift) + wide) * visible);
      }
      if (side === 0 && tear) {
        tear.write("tearGlint", clamp(tear.read("tearGlint") + detail("tear")) * ease((aperture - .10) / .42));
      }
      // Foreshortening under the fringe needs a little more travel than
      // the flat drawing. Preserve the different slopes of the two arches.
      const browY = heldSum("brows", side);
      brows[side]?.(.006 * browY * (browY < 0 ? 1.65 : 1), [-17.5, 13.65][side] * heldSum("browAngles", side));
      const fold = heldSum("fold", side);
      const foldAngle = side === 0 ? (fold < 0 ? -15 : -28) : (fold < 0 ? 15 : 26.4);
      ears[side]?.(0, foldAngle * fold + [3.8, -9.2][side] * heldSum("ears", side) +
        [2.3, -2.3][side] * heldSum("tips", side));
    }

    const {open, line} = mouths;
    if (!open || !line || (!speaking.voiced && !held.length)) return;
    const oldHide = line.read("mouthRestHide");
    const oldOpening = mouthSample(clamp(open.read("mouthOpen")), 1, 0);
    let opening = speaking.voiced ? clamp(speaking.mouthOpen) : oldOpening;
    if (speaking.voiced && speaking.surprise) {
      opening *= 1 - clamp(speaking.holdLips) * (1 - ease((opening - .12) / .34));
      opening *= 1 - clamp(speaking.surprise) * (1 - ease((opening - .04) / .045));
    }
    // Retrieve the form from the visible drawing. During the gasp, the
    // closed drawing has zero weight, but its counterpart still articulates.
    const corners = oldOpening * (1.68 - .68 * oldOpening);
    let form = line.read("mouthSmile") - line.read("mouthFrown") +
      oldHide * (open.read("mouthSmile") - open.read("mouthFrown")) / Math.max(.001, corners);
    let concern = open.read("mouthConcern") / (1 - .58 * oldOpening);
    for (const {face, weight, name} of held) {
      form += (face.mouth ?? 0) * weight;
      const strength = name.startsWith("Sad_") ? 1 : name.startsWith("Angry_") ? .64 :
        name.startsWith("Serious_") ? .50 : 0;
      if (strength) concern += strength * ease(-(face.mouth ?? 0) / .77) * weight;
    }
    form += speaking.travel * opening;
    const surprise = speaking.surprise * (1 - ease(opening / .16));
    form += (-.70 - form) * surprise;
    if (Number.isFinite(speaking.mouthForm) && speaking.voiced) form = speaking.mouthForm;
    const weights = voiceMouthWeights(opening, form);
    const round = open.read("mouthRound");
    // Keep silent Surprise's baked gasp until the live reply takes over.
    open.write("mouthOpen", weights.opening);
    line.write("mouthRestHide", weights.lineHide);
    open.write("mouthSmile", weights.openSmile);
    open.write("mouthFrown", weights.openFrown);
    const rounding = speaking.voiced ? Math.max(round, clamp(speaking.round)) * ease(opening / .055) : round;
    open.write("mouthRound", rounding);
    open.write("mouthGather", mouthGather(opening, rounding));
    // The contact keys translate whole columns, never opening the mouth
    // when a speaking smile transitions into a closed accent or vice versa.
    const muted = surprise * (1 - weights.lineHide);
    open.write("mouthConcern", clamp(concern) * (1 - .58 * opening));
    line.write("mouthConcern", clamp(concern) * (1 - weights.lineHide));
    open.write("mouthSealSmile", weights.lineSmile);
    open.write("mouthSealFrown", weights.lineFrown);
    open.write("mouthSealQuiet", muted);
    line.write("mouthSmile", weights.lineSmile);
    line.write("mouthFrown", weights.lineFrown);
    line.write("mouthQuietLine", muted);
  }

  return { apply, restore() { for (const patch of patches) patch.restore(); } };
}

export function createJadeARAnimation(root, clips, definitions = []) {
  const mixer = new AnimationMixer(root);
  const byName = new Map(clips.map(clip => [clip.name, clip]));
  const metadata = new Map(definitions.map(clip => [clip.name, clip.extras]));
  const idleClip = byName.get("Idle");
  // Only fade the tracks an incoming or outgoing gesture actually drives.
  // The chest and cloth keep breathing. A wink also leaves the head and
  // fringe alone. Share one clock and one action per set of overrides.
  const grouped = new Map();
  for (const track of idleClip.tracks) {
    const overrides = clips.filter(c => c !== idleClip && c.tracks.some(t => t.name === track.name));
    const key = JSON.stringify(overrides.map(c => c.name));
    if (!grouped.has(key)) grouped.set(key, {overrides: new Set(overrides), tracks: []});
    grouped.get(key).tracks.push(track);
  }
  const layers = Array.from(grouped.values(), ({overrides, tracks}, index) => {
    const action = mixer.clipAction(new AnimationClip("Idle " + index, idleClip.duration, tracks)).play();
    action.paused = true;
    return {action, overrides};
  });
  const face = createFace(root);
  // Transient offsets are restored before the mixer, including on paused
  // clips that leave a bone untouched. No jaw, eyes or ground anchors move.
  const head = root.getObjectByName("head"), chest = root.getObjectByName("chest");
  const headBase = head?.quaternion.clone(), chestBase = chest?.quaternion.clone();
  let applied = false;
  function restorePose() {
    if (!applied) return;
    head.quaternion.copy(headBase);
    if (chest) chest.quaternion.copy(chestBase);
    applied = false;
  }
  function applyPose(pose) {
    if (!head || !pose || ![pose.yaw, pose.pitch, pose.roll, pose.lean].every(Number.isFinite)) return;
    const rad = Math.PI / 180;
    headBase.copy(head.quaternion);
    if (chest) chestBase.copy(chest.quaternion);
    applied = true;
    if (pose.eye === 0 && pose.focus) head.rotation.y *= 1 - clamp(pose.focus);
    head.rotateY(clamp(pose.yaw, -16, 16) * rad);
    head.rotateX(-clamp(pose.pitch, -10, 10) * rad);
    head.rotateZ(clamp(pose.roll, -6, 6) * rad);
    if (chest) chest.rotateZ(-2.2 * rad * clamp(pose.lean));
  }
  let state = {};
  let active = null;
  let outgoing = null;
  let selectedClip;
  let selectedSequence;
  let firstTime;

  function stop(gesture) {
    if (!gesture) return;
    gesture.action.stop();
    mixer.uncacheClip(gesture.action.getClip());
  }

  function start(clip, now) {
    const action = mixer.clipAction(clip.clone());
    action.setLoop(LoopOnce, 1).play();
    action.paused = true;
    return {action, clip, sequence: state.sequence, startedAt: localTime(state.startedAt, now),
      directions: metadata.get(clip.name), surprise: clip.name.startsWith("Surprised_"),
      fadeAt: Infinity, face: state.heldFace, heard: false};
  }

  function drawGesture(gesture, now, held, speaking) {
    if (!gesture) return 0;
    const clock = Math.min(now, gesture.fadeAt);
    const age = Math.max(0, (clock - gesture.startedAt) / 1000);
    const duration = gesture.clip.duration;
    const enter = ease(age * 1000 / FADE_IN_MS);
    const exit = 1 - ease((now - gesture.fadeAt) / FADE_OUT_MS);
    const holdStart = Math.max(.72, duration - .52);
    const hold = gesture.face ? ease((age - holdStart) / (duration - holdStart)) : 0;
    const weight = enter * exit;
    const details = gesture.directions?.heldDetails;
    if (hold * weight > 0) held.push({face: gesture.face, weight: hold * weight, name: gesture.clip.name, details});
    // Keep clips absolute so the idle and accent poses can share the same leg
    // chain without accumulating offsets at the fixed point of contact.
    const accent = weight * (1 - (gesture.face ? hold : ease((age - holdStart) / (duration - holdStart))));
    speaking.travel += (gesture.directions?.mouthFormTravel ?? 0) * accent;
    if (gesture.surprise) {
      const visible = gesture.face ? weight : accent;
      speaking.surprise += visible;
      speaking.round += (details?.round ?? 0) * visible * ease((age - .12) / .16);
      speaking.holdLips += (details?.holdLips ?? 0) * visible * ease((age - .14) / .16);
    }
    gesture.action.time = Math.min(age, duration);
    gesture.action.setEffectiveWeight(accent);
    return accent;
  }

  function update(now, cue) {
    firstTime ??= now;
    restorePose();
    face.restore();
    const clip = state.clip && state.clip !== "Idle" ? byName.get(state.clip) : null;
    if (clip && state.phase !== "idle" && (clip !== selectedClip || state.sequence !== selectedSequence)) {
      selectedClip = clip;
      selectedSequence = state.sequence;
      stop(outgoing);
      outgoing = active;
      if (outgoing) outgoing.fadeAt = Math.min(outgoing.fadeAt, now);
      active = start(clip, now);
    }
    if (active) {
      active.face = state.heldFace ?? active.face;
      if (!clip || state.phase === "idle" || state.phase === "return") {
        active.fadeAt = Math.min(active.fadeAt, localTime(state.phaseChangedAt ?? state.returnAt, now));
      }
      if (now >= active.fadeAt + FADE_OUT_MS) { stop(active); active = null; }
    }
    if (outgoing && now >= outgoing.fadeAt + FADE_OUT_MS) { stop(outgoing); outgoing = null; }
    const elapsed = now - firstTime;
    const held = [];
    const speaking = {travel: 0, surprise: 0, round: 0, holdLips: 0};
    const leaving = drawGesture(outgoing, now, held, speaking);
    const entering = drawGesture(active, now, held, speaking);
    const idleTime = (elapsed / 1000) % idleClip.duration;
    for (const {action, overrides} of layers) {
      action.time = idleTime;
      if (!overrides.size) continue;
      const fadeOut = overrides.has(outgoing?.clip) ? leaving : 0;
      const fadeIn = overrides.has(active?.clip) ? entering : 0;
      action.setEffectiveWeight(Math.max(0, 1 - fadeOut - fadeIn));
    }
    mixer.update(0);
    if (active) active.heard ||= Boolean(state.speaking);
    const gestureWeight = clamp(leaving + entering);
    const focus = clamp(state.voluntary?.focus ?? 0);
    const follow = cue ? cue.attention * (1 - focus) * (1 - gestureWeight * .85) : 0;
    const weight = focus + follow * .72;
    const gaze = weight > 0 ? {
      x: (focus * (state.voluntary?.eye ?? 0) + follow * .72 * (cue?.x ?? 0)) / weight,
      y: follow * .72 * (cue?.y ?? 0) / weight, weight,
    } : null;
    face.apply(held, {
      ...speaking, surprise: clamp(speaking.surprise),
      voiced: Boolean(state.speaking || active?.heard || outgoing?.heard),
      mouthOpen: state.speaking ? state.mouthOpen ?? 0 : 0,
      mouthForm: state.mouthForm,
    }, elapsed, gestureWeight, gaze);
    if (state.voluntary || !cue) applyPose(state.voluntary);
    else applyPose({yaw:cue.yaw * follow, pitch:cue.pitch * follow, roll:0, lean:0});
  }

  return {
    update,
    setState(next) { state = next ?? {}; },
    dispose() { restorePose(); face.restore(); mixer.stopAllAction(); mixer.uncacheRoot(root); },
  };
}
