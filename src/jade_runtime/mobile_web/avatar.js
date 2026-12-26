/* Private Live2D Web renderer. The server's palette supplies the caption and
 * classic expressions. r21 plays one A/B accent and holds its expression.
 */
"use strict";
(() => {
  const target = document.getElementById("avatar-container");
  const fallback = document.getElementById("avatar-fallback");
  const status = document.getElementById("avatar-state");
  const mood = document.getElementById("mood-line");
  const room = document.querySelector?.(".room");
  const DEFAULT_PROFILE = Object.freeze({id:"classic", label:"Jade classique (r20)", available:true,
    manifestUrl:"/model/Jade.model3.json", presentation:"seated", classicIntents:true, idleMotion:"Idle"});
  const R21_HAIRSTYLES = Object.freeze([
    Object.freeze({id:"classic", label:"Longs ébouriffés", value:0}),
    Object.freeze({id:"floral-long-bob", label:"Carré long", value:1}),
  ]);
  const NO_HAIRSTYLES = Object.freeze([]);
  const R21_OUTFITS = Object.freeze([
    Object.freeze({id:"green", label:"Robe verte", value:0}),
    Object.freeze({id:"base", label:"Sous-vêtements", value:1}),
    Object.freeze({id:"gothic", label:"Robe rétro gothique", value:2}),
    Object.freeze({id:"winter", label:"Cozy hiver", value:3}),
    Object.freeze({id:"rose", label:"Rose poudré", value:4}),
  ]);
  const NO_OUTFITS = Object.freeze([]);
  const OUTFIT_MENU = Object.freeze([...R21_OUTFITS].sort((a,b) =>
    a.id === b.id ? 0 : a.id === "base" ? 1 : b.id === "base" ? -1 : a.label.localeCompare(b.label, "fr")));
  const LOCAL_CHOICE = Object.freeze({id:"local", label:"Local",
    value:R21_OUTFITS.find(item => item.id === "base").value});
  const LOCAL_MENU = Object.freeze([...OUTFIT_MENU, LOCAL_CHOICE]);
  const LOCAL_PAGE = 4;
  let localAvailable = false, localPage = null;
  let model = null;
  let modelLease = null;
  let activeProfile = null;
  let desiredProfile = null;
  let selectionVersion = 0;
  let selectionQueue = Promise.resolve();
  let pendingSelection = null;
  let cleanupBlocked = false;
  let standingCamera = null;
  let framing = {x:0, y:0, zoom:1};
  let savedFraming = null, fittingSlot = "";
  let shakeImpulse = null;
  let touchSpeed = null;
  let shakeLayer = null;
  let rendererState = Object.freeze({status:"idle", modelId:null, requestedId:"classic", message:""});
  let headIsolation = null;
  let seatedComposition = null;
  let pixi = null;
  let mouth = 0;
  let palette = null;
  let pendingIntent = "neutral";
  let r21Reply = null;
  let replySequence = 0;
  let bodyState = Object.freeze({version:1, model:"unavailable", phase:"unavailable", intent:"neutral", visible:false,
    capabilities:Object.freeze([])});
  let releaseMotionBindings = null;
  let r21Hair = null;
  let r21Outfit = null;
  let observer = null;
  let visibilityObserver = null;
  let onScreen = true; // Graceful fallback if IntersectionObserver is unavailable.
  let renderRunning = false;
  let hasStartedRendering = false;
  let resumeFromPause = false;
  let visibilityPauseTimer = null;
  const VIEWPORT_PAUSE_DELAY_MS = 6500;
  let resetTimer = null;
  let motionTimer = null;
  let speaking = false;
  const counts = Object.create(null);
  const R21_MOTIONS = Object.freeze({
    neutral:"Neutral", playful:"Playful", excited:"Excited", curious:"Curious",
    tender:"Tender", reassuring:"Reassuring", serious:"Serious", sad:"Sad", angry:"Angry", surprised:"Surprised",
  });
  const R21_CAPTIONS = {
    neutral:"Échange paisible", playful:"Petite malice", excited:"Élan enthousiaste",
    curious:"Attention intriguée", tender:"Douceur", reassuring:"Présence apaisante",
    serious:"Concentration tranquille", sad:"Peine retenue", angry:"Indignation", surprised:"Surprise",
  };
  const R21_EAR_BREATH = [
    {id:"ParamJadeEarFollowL", side:0, delayMs:130, gain:.34},
    {id:"ParamJadeEarFollowR", side:1, delayMs:185, gain:.30},
  ];
  // Extra channels for the authored wink and refusal accents.
  const R21_UPPER_FACE = {
    playful: {index:0, mouth:.40, mouthAtFullOpen:.26, brows:[.16,.08], aperture:[1, 1], browAngles:[-.09, -.04],
      ears:{keys:[[.10,0,.10], [.30,0,.95], [.44,0,.98], [.66,0,.93],
        [.84,0,.63], [1.06,0,.18], [1.24,0,0]]},
      fold:{keys:[[.11,0,0], [.23,0,-.14], [.36,0,-.32], [.50,0,-.32],
        [.68,0,-.25], [.87,0,-.14], [1.04,0,-.05], [1.18,0,0]]}},
    angry: {index:1, mouth:-.90, mouthAtFullOpen:-.66, brows:[-.40,-.36], aperture:[.76,.88], browAngles:[-.44,-.32],
      ears:{keys:[[.10,-.13,-.11], [.32,-.86,-.80], [.50,-.80,-.69],
        [.84,-.69,-.32], [1.14,-.64,-.15], [1.45,-.60,-.14]]},
      fold:{keys:[[.10,.30,.24], [.32,1,.92], [.50,.97,.86],
        [.84,.86,.46], [1.14,.77,.24], [1.45,.75,.19]]},
      lidTension:{keys:[[.08,.22,.17], [.29,1,.78], [.50,.98,.76],
        [.84,.84,.64], [1.14,.74,.57]]}},
  };
  const NATIVE_FACE_PAIRS = {
    fold:["ParamJadeEarFoldL","ParamJadeEarFoldR"],
    lidTension:["ParamJadeRefusalLidL","ParamJadeRefusalLidR"],
  };
  // Sustained speech poses, L/R in native model coordinates. A then B.
  // Each entry is an absolute destination for the local expression contribution.
  // Crossfade to it from the visible accent so shared channels are applied once.
  const R21_HELD_FACE = {
    neutral: [
      {mouth:-.08, eyes:[1,1], brows:[.045,.025], browAngles:[0,0], ears:[0,0]},
      {mouth:-.08, eyes:[.97,.97], brows:[.02,.02], browAngles:[0,0], ears:[-.025,-.025], fold:[.12,.12]},
    ],
    playful: [
      {mouth:.42, eyes:[1,1], brows:[.16,.22], browAngles:[-.09,.06], ears:[0,.68], fold:[0,-.35]},
      {mouth:.49, eyes:[.86,.97], brows:[-.10,.22], browAngles:[-.22,0], ears:[.03,.12], fold:[-.10,-.22]},
    ],
    excited: [
      {mouth:.63, eyes:[1.06,1.06], brows:[.53,.53], browAngles:[.03,.03], ears:[.29,.29], fold:[-.58,-.58]},
      {mouth:.77, eyes:[.94,.97], brows:[.62,.56], browAngles:[.08,.08], ears:[.20,.12], fold:[-.45,-.33]},
    ],
    curious: [
      {mouth:-.27, eyes:[.95,.95], brows:[.07,.55], browAngles:[-.04,.25], ears:[0,.91], tips:[0,.86], fold:[0,-.86]},
      {mouth:-.46, eyes:[1.01,1.01], brows:[.55,-.14], browAngles:[.29,0], ears:[.12,.12], fold:[-.28,-.28]},
    ],
    tender: [
      {mouth:.29, eyes:[.75,.75], brows:[.20,.20], browAngles:[.29,.29], ears:[-.10,-.10], fold:[.48,.48]},
      {mouth:.12, eyes:[.84,.84], brows:[.13,.11], browAngles:[.16,.16], ears:[.08,.08], fold:[-.32,-.32]},
    ],
    reassuring: [
      {mouth:.20, eyes:[.91,.91], brows:[.10,.10], browAngles:[.07,.07], ears:[-.06,-.06], fold:[.39,.39]},
      {mouth:.16, eyes:[.95,.95], brows:[.16,.16], browAngles:[.10,.10], ears:[.10,.12], fold:[-.36,-.39]},
    ],
    serious: [
      {mouth:-.65, eyes:[.76,.76], brows:[-.23,-.23], browAngles:[-.05,-.05], ears:[.15,.15], fold:[-.39,-.39]},
      {mouth:-.58, eyes:[.94,.94], brows:[.14,.14], browAngles:[.035,.035], ears:[.08,.08], fold:[-.25,-.25]},
    ],
    sad: [
      {mouth:-.88, eyes:[.75,.75], brows:[.31,.31], browAngles:[.66,.66], ears:[-.13,-.13], fold:[.59,.61]},
      {mouth:-.75, eyes:[.85,.85], brows:[.30,.30], browAngles:[.55,.49], ears:[-.06,-.11], fold:[.35,.47]},
    ],
    angry: [
      {mouth:-.81, eyes:[.80,.80], brows:[-.54,-.54], browAngles:[-.69,-.69], ears:[.10,.10], fold:[-.95,-.95], lidTension:[.38,.38]},
      {mouth:-.90, eyes:[.76,.88], brows:[-.42,-.36], browAngles:[-.48,-.33], ears:[0,0], fold:[1,.92], lidTension:[.74,.57]},
    ],
    surprised: [
      {mouth:-.37, eyes:[1.12,1.12], brows:[.72,.72], browAngles:[.18,.18], ears:[.98,.98], tips:[1,1], fold:[-.98,-.98]},
      {mouth:-.70, eyes:[1.11,1.11], brows:[.76,.76], browAngles:[.12,.12], ears:[-.24,-.24], fold:[.27,.27]},
    ],
  };
  // The downloaded gesture is optional. Only use this still pose if its
  // request actually fails. A cold download must not flash a different face.
  const fallbackMouth = {neutral:.06, playful:.40, excited:.56, curious:-.28, tender:.23,
    reassuring:.34, serious:-.74, sad:-1, angry:-.90, surprised:-.20};
  const hairAccents = ["ParamJadeHairLockL","ParamJadeHairLockR","ParamJadeHairBangCenterL",
    "ParamJadeHairBangCenterR","ParamJadeHairAhoge","ParamJadeHairBackTips"];
  // Eyelids are multipliers on the live blink. Other tracks are offsets from
  // the current pose, except MouthForm, which selects the expression's lip shape.
  const LOCAL_MOTION_IDS = ["ParamEyeLOpen","ParamEyeROpen","ParamAngleZ","ParamAngleY","ParamAngleX",
    "ParamJadeEarTwitchL","ParamJadeEarTwitchR","ParamBrowLY","ParamBrowRY",
    "ParamBrowLAngle","ParamBrowRAngle","ParamMouthForm","ParamEyeBallX","ParamEyeBallY",
    "ParamJadeEarFollowL","ParamJadeEarFollowR",...Object.values(NATIVE_FACE_PAIRS).flat(),...hairAccents];
  const mouthFormIndex = LOCAL_MOTION_IDS.indexOf("ParamMouthForm");
  const earTracks = ["ParamJadeEarFollowL","ParamJadeEarFollowR","ParamJadeEarTwitchL","ParamJadeEarTwitchR",
    ...NATIVE_FACE_PAIRS.fold];
  const browTracks = ["ParamBrowLY","ParamBrowRY","ParamBrowLAngle","ParamBrowRAngle"];
  // Local accent tracks in seconds from the first rendered motion frame. Values
  // replace the corresponding clip channel before blending into the held face.
  // In a front view, the character's R side appears on the left of the display.
  const R21_ACCENT_TIMING = {
    neutral: [
      {
        ParamEyeBallX: [[0,0],[.07,0],[.20,.85],[.29,.94],[.78,.92],[.87,.88],[1.01,.22],[1.08,-.03],[1.17,0]],
        ParamEyeBallY: [[0,0],[.09,0],[.27,.07],[.83,.07],[1.12,0]],
      },
      null,
    ],
    playful: [
      {
        ParamAngleZ: [[0,0],[.075,-.45],[.15,.8],[.29,6.45],[.41,7.5],[.78,7.2],[.86,6.8],[.98,3.8],[1.10,-.3],[1.17,0]],
      },
      {
        ParamEyeBallX: [[0,0],[.07,0],[.22,-.92],[.78,-.89],[.86,-.84],[.99,-.26],[1.08,.04],[1.16,0]],
        ParamEyeBallY: [[0,0],[.11,0],[.26,.07],[.81,.06],[1.09,0]],
      },
    ],
    curious: [
      null,
      {
        ParamJadeEarFoldL: [[0,0],[.09,.12],[.23,.56],[.34,.69],[.77,.67],[.86,.60],[1.01,0],[1.13,-.34],[1.27,-.25]],
        ParamJadeEarFoldR: [[0,0],[.09,.12],[.23,.56],[.34,.69],[.77,.67],[.86,.60],[1.01,0],[1.13,-.34],[1.27,-.25]],
        ParamJadeEarTwitchL: [[0,0],[.82,0],[.93,.035],[1.12,.33],[1.30,.21]],
        ParamJadeEarTwitchR: [[0,0],[.82,0],[.93,.035],[1.12,.33],[1.30,.21]],
      },
    ],
    tender: [
      {
        ParamAngleZ: [[0,0],[.10,.4],[.27,5.4],[.42,7.7],[.71,7.8],[.85,7.55],[.98,5.4],[1.12,1.3],[1.23,0]],
      },
      {
        ParamEyeBallY: [[0,0],[.105,-.18],[.25,-.54],[.36,-.59],[.78,-.56],[.87,-.50],[1.01,-.16],[1.12,.025],[1.22,0]],
        ParamEyeLOpen: [[0,1],[.12,.9],[.25,.76],[.38,.73],[.81,.75],[.91,.76],[1.12,.85],[1.26,.84]],
        ParamEyeROpen: [[0,1],[.12,.9],[.25,.76],[.38,.73],[.81,.75],[.91,.76],[1.12,.85],[1.26,.84]],
        ParamBrowLY: [[0,0],[.13,.14],[.30,.25],[.77,.24],[.87,.22],[1.16,.13]],
        ParamBrowRY: [[0,0],[.15,.10],[.32,.20],[.79,.19],[.89,.18],[1.18,.11]],
        ParamBrowLAngle: [[0,0],[.16,.08],[.36,.20],[.82,.20],[1.18,.16]],
        ParamBrowRAngle: [[0,0],[.16,.08],[.36,.20],[.82,.20],[1.18,.16]],
        ParamJadeEarFoldR: [[0,0],[.08,.10],[.14,.16],[.27,-.19],[.43,-.50],[.82,-.48],[.94,-.44],[1.19,-.32]],
      },
    ],
    reassuring: [
      {
        ParamAngleY: [[0,0],[.09,-.65],[.24,-4.8],[.38,-7.25],[.78,-7.1],[.87,-6.8],[1.01,-4.6],[1.15,-1.1],[1.23,0]],
        ParamEyeLOpen: [[0,1],[.12,.92],[.29,.84],[.43,.82],[.80,.82],[.90,.84],[1.14,.94],[1.24,.93]],
        ParamEyeROpen: [[0,1],[.12,.92],[.29,.84],[.43,.82],[.80,.82],[.90,.84],[1.14,.94],[1.24,.93]],
        ParamBrowLY: [[0,0],[.11,.12],[.26,.21],[.72,.20],[.85,.19],[1.15,.10]],
        ParamBrowRY: [[0,0],[.11,.12],[.26,.21],[.72,.20],[.85,.19],[1.15,.10]],
        ParamJadeEarFoldL: [[0,0],[.30,0],[.43,.13],[.61,.48],[.75,.58],[.99,.56],[1.16,.48],[1.35,.39]],
        ParamJadeEarFoldR: [[0,0],[.30,0],[.43,.13],[.61,.48],[.75,.58],[.99,.56],[1.16,.48],[1.35,.39]],
      },
      {
        ParamEyeLOpen: [[0,1],[.13,.88],[.27,.84],[.73,.85],[.84,.85],[.98,.93],[1.10,.985],[1.24,.97]],
        ParamEyeROpen: [[0,1],[.13,.88],[.27,.84],[.73,.85],[.84,.85],[.98,.93],[1.10,.985],[1.24,.97]],
      },
    ],
    serious: [
      null,
      {
        ParamJadeEarFoldL: [[0,0],[.10,.03],[.23,.20],[.38,.35],[.54,.39],[.80,.38],[.90,.32],[1.04,.04],[1.16,-.27],[1.25,-.31],[1.42,-.25]],
        ParamJadeEarFoldR: [[0,0],[.10,.03],[.23,.20],[.38,.35],[.54,.39],[.80,.38],[.90,.32],[1.04,.04],[1.16,-.27],[1.25,-.31],[1.42,-.25]],
      },
    ],
  };
  const R21_PERMANENT_AXES = {
    curious: [[...earTracks,...browTracks,"ParamMouthForm","ParamEyeLOpen","ParamEyeROpen"],
      [...browTracks,"ParamMouthForm"]],
    tender: [[...earTracks,...browTracks,"ParamMouthForm"]],
    angry: [earTracks,[...earTracks,...browTracks]],
  };
  // Surprise keeps the ear pose reached at the shock. The hair follows its
  // original recoil, while the actual ear channels stop returning to rest.
  const surpriseEars = [0,1].map(index => Object.fromEntries(earTracks.map(id => {
    const pose = R21_HELD_FACE.surprised[index];
    const pair = id.includes("Follow") ? pose.ears : id.includes("Twitch") ? pose.tips : pose.fold;
    return [id, [[0,0],[.17,0],[index ? .38 : .34,pair?.[id.endsWith("L") ? 0 : 1] ?? 0]]];
  })));
  function heldFace(intent, index) {
    const {eyes, brows, browAngles, ears, tips = [0,0], mouth, ...native} = R21_HELD_FACE[intent][index];
    const values = {
      ParamEyeLOpen:eyes[0], ParamEyeROpen:eyes[1],
      ParamBrowLY:brows[0], ParamBrowRY:brows[1],
      ParamBrowLAngle:browAngles[0], ParamBrowRAngle:browAngles[1],
      ParamJadeEarFollowL:ears[0], ParamJadeEarFollowR:ears[1],
      ParamJadeEarTwitchL:tips[0], ParamJadeEarTwitchR:tips[1],
      ParamMouthForm:mouth,
    };
    for (const [key, ids] of Object.entries(NATIVE_FACE_PAIRS)) {
      if (native[key]) {
        values[ids[0]] = native[key][0];
        values[ids[1]] = native[key][1];
      }
    }
    return LOCAL_MOTION_IDS.map(id => values[id] ?? 0);
  }
  const EAR_BREATH_REST = .43;
  const FACE_FADE_IN_MS = 140;
  const FACE_FADE_OUT_MS = 220;
  const FACE_AFTER_AUDIO_MS = 600;
  const FACE_TEXT_MS = 1500;
  const CURIOUS_EAR_RELEASE_MS = 230;
  const CURIOUS_EAR_RISE_MS = 250;
  const CURIOUS_EAR_SWAP_MS = CURIOUS_EAR_RELEASE_MS + CURIOUS_EAR_RISE_MS;
  // Both approved pilot clips reach their identifying pose at 380 ms.
  const PILOT_PEAK_MS = 380;
  const PILOT_SILENT_HOLD_MS = 650;
  const FORCE_MOTION = 3;
  const R21_MOTION_PARAMETERS = [
    "ParamAngleX", "ParamAngleY", "ParamAngleZ", "ParamBodyAngleX", "ParamBodyAngleZ",
    "ParamBreath", "ParamEyeBallX", "ParamEyeBallY", "ParamBrowLY", "ParamBrowRY",
    "ParamBrowLAngle", "ParamBrowRAngle", "ParamMouthForm", "ParamJadeEarTwitchL", "ParamJadeEarTwitchR",
    "ParamJadeIdleLean", "ParamJadeLegRelaxL", "ParamJadeLegRelaxR", "ParamJadeWeightShift", "ParamJadeArmFollow",
  ];
  const SHAKE_DURATION = 1.05;

  function playMotion(group, index, priority) {
    try {
      const result = model?.motion?.(group, index, priority);
      return result?.catch?.(() => false) ?? result;
    } catch (_) { return false; /* Optional motion failure must not block chat. */ }
  }

  // Three short voluntary layers can share a frame with speech, expressions,
  // breathing and tracking. This clock is sampled by the active renderer only.
  const voluntary = new Map();
  const lightGraphics = window.navigator?.hardwareConcurrency <= 4 ||
    window.navigator?.deviceMemory <= 4 || window.navigator?.connection?.saveData === true;
  // Only constrain the display ticker. Audio/analyser callbacks and the
  // wall-clock motion envelopes must keep their original time base.
  function adjustRenderRate() {
    if (!pixi?.ticker) return;
    const active = speaking || r21Reply || voluntary.size || joints?.player.run || shakeImpulse;
    const fps = lightGraphics ? (active ? 30 : 20) : (active ? 60 : 30);
    if (pixi.ticker.maxFPS !== fps) pixi.ticker.maxFPS = fps;
  }
  let r21Axes = [];
  const motionDuration = Object.freeze({left:1810, right:1810, center:1150,
    nod:1040, shake_head:1190, rest:3580});
  const nodCurve = [[0,0],[.12,1.3],[.315,-8.7],[.52,1.45],[.70,-3.6],[.91,.54],[1.04,0]];
  const noCurve = [[0,0],[.17,-6],[.42,8.3],[.65,-7],[.85,3.8],[1.03,-.74],[1.19,0]];

  function endVoluntary(layer, status) {
    if (voluntary.get(layer.kind) !== layer) return;
    voluntary.delete(layer.kind);
    try { layer.finish?.(status); } catch (_) { /* A missing observer must not stop rendering. */ }
  }

  function cancelVoluntary() {
    for (const layer of voluntary.values()) endVoluntary(layer, "interrupted");
  }

  let activity = null, activityAt = 0;
  function setOccupation(kind) {
    if (!["reading","drawing","tea","rest"].includes(kind) || !bodyState.visible ||
        bodyState.model !== "r21" || speaking || r21Reply || voluntary.size ||
        !r21Axes.includes("gesture")) {
      activity = null;
      return false;
    }
    if (activity !== kind) { activity = kind; activityAt = performance.now(); }
    return true;
  }

  function idleAttention(core, now) {
    if (speaking || r21Reply || !bodyState.visible || !activity) return;
    // Timed head and eye movements use the live Cubism pose as their base.
    // Never adjust the lip, expression, hair or blink tracks.
    const t = (now - activityAt) / 1000;
    const weight = easePose(clamp(t / .85, 0, 1));
    const reading = activity === "reading", sketching = activity === "drawing";
    const line = (t / 3.8) % 1;
    const focus = reading ? (line < .86 ? line / .86 : (1 - line) / .14) * .68 - .34 :
      sketching ? .29 * Math.sin(t * 1.53) : .22 * Math.sin(t * .44);
    const nod = reading ? -6.9 + .55 * Math.cos(t * 1.6) :
      sketching ? -5.3 - 1.8 * Math.cos(t) : activity === "tea" ? -1 + 3 * Math.sin(t * .75) : -2;
    core.addParameterValueById("ParamAngleY", nod * weight);
    core.addParameterValueById("ParamAngleX", (sketching ? -5 + focus * 7 : focus * 9) * weight);
    if (r21Axes.includes("gaze")) core.setParameterValueById("ParamEyeBallX", focus, weight * .88);
    if (r21Axes.includes("posture")) {
      core.addParameterValueById("ParamAngleZ", (sketching ? -4 : 2) * weight);
      core.addParameterValueById("ParamJadeIdleLean", (.17 + .06 * Math.sin(t * 1.8)) * weight);
    }
  }

  function focusDirection(focus) {
    if (!focus || bodyState.model !== "r21" || focus.room !== room?.dataset.room ||
        room.dataset.arActive === "true" || !standingCamera || !model ||
        ![focus.x,focus.y].every(n => Number.isFinite(n) && n >= 0 && n <= 1)) return null;
    const frame = framingLayout();
    const box = room.querySelector(focus.room === "bedroom" ? ".bedroom-frame" : ".room-plane")?.getBoundingClientRect();
    if (!frame || !box?.width || !box.height) return null;
    const x = frame.canvas.left + frame.cssX * model.position.x;
    const y = frame.canvas.top + frame.cssY * (model.position.y +
      standingCamera.height * model.scale.y * (R21_EYES.y - .5));
    const dx = (box.left + box.width * focus.x - x) / box.width;
    const dy = (y - box.top - box.height * focus.y) / box.height;
    if (!Number.isFinite(dx + dy)) return null;
    return {room:focus.room, side:clamp(dx * 3, -1, 1), pitch:clamp(dy * 28, -7, 6)};
  }

  function beginVoluntary(command, finish, focus) {
    const point = focus ? focusDirection(focus) : null;
    if (focus && (!point || command.kind !== "gaze")) return {status:"unavailable"};
    if (!bodyState.visible || !Object.hasOwn(motionDuration, command.value)) return {status:"unavailable"};
    activity = null;
    window.JadeRooms?.interrupt?.();
    const old = voluntary.get(command.kind);
    if (old) endVoluntary(old, "interrupted");
    voluntary.set(command.kind, {kind:command.kind, value:command.value, finish, point,
      model:bodyState.model, at:performance.now(), frames:0, reached:false});
    return {status:"accepted"};
  }

  function voluntaryPose(now, renderer) {
    if (!voluntary.size) return null;
    const pose = {yaw:0, pitch:0, roll:0, lean:0, eye:0, focus:0};
    const sampled = [];
    for (const layer of voluntary.values()) {
      if (layer.model !== renderer || document.hidden || !bodyState.visible ||
          (layer.point && layer.point.room !== room?.dataset.room)) {
        endVoluntary(layer, "interrupted");
        continue;
      }
      const age = Math.max(0, now - layer.at), duration = motionDuration[layer.value];
      if (age >= duration) {
        endVoluntary(layer, layer.reached && layer.frames >= 2 ? "confirmed" : "unknown");
        continue;
      }
      sampled.push(layer);
      const envelope = (from, rise, decay) => easePose(clamp((age - from) / rise, 0, 1)) *
        easePose(clamp((duration - age) / decay, 0, 1));
      if (layer.kind === "gaze") {
        // Saccade first, head following the gaze with a small delay.
        const side = layer.point?.side ?? (layer.value === "left" ? -1 : layer.value === "right" ? 1 : 0);
        if (layer.point) pose.pitch += layer.point.pitch * envelope(84, 310, 440);
        pose.focus = envelope(0, 155, 310);
        pose.eye = side * .72;
        pose.yaw += side * 7.5 * envelope(84, 310, 440);
      } else if (layer.kind === "gesture") {
        if (layer.value === "nod") pose.pitch += sampleAccentKeys(nodCurve, age / 1000);
        else pose.yaw += sampleAccentKeys(noCurve, age / 1000);
      } else {
        pose.lean = envelope(0, 720, 880);
        pose.roll += 4.7 * envelope(160, 670, 790);
        pose.pitch -= 3 * pose.lean;
      }
    }
    if (!sampled.length) return null;
    pose.applied = () => {
      for (const layer of sampled) {
        layer.frames++;
        if (now - layer.at >= 175 && now - layer.at <= motionDuration[layer.value] * .74)
          layer.reached = true;
      }
    };
    return pose;
  }

  function applyVoluntary(core, now) {
    const pose = voluntaryPose(now, "r21");
    if (!pose) return;
    if (pose.focus) core.setParameterValueById("ParamEyeBallX", pose.eye, pose.focus);
    if (pose.yaw) core.addParameterValueById("ParamAngleX", pose.yaw);
    if (pose.pitch) core.addParameterValueById("ParamAngleY", pose.pitch);
    if (pose.roll) core.addParameterValueById("ParamAngleZ", pose.roll);
    if (pose.lean) {
      core.addParameterValueById("ParamBodyAngleZ", -2.6 * pose.lean);
      core.addParameterValueById("ParamJadeIdleLean", .32 * pose.lean);
      core.addParameterValueById("ParamJadeArmFollow", -.16 * pose.lean);
    }
    pose.applied();
  }

  // Face and joints have independent clocks. Only this channel owns limb gestures.
  const pilots = ["wave","offer_palm","hand_to_heart","shrug","step_back","victory"];
  const playedReplies = new Set();
  let joints = null, performanceState = null;
  function performGesture(command, {phrase=false, ref, onComplete, focus} = {}) {
    const value = command?.value, side = command?.side ?? "auto";
    if (!["auto","right","left"].includes(side) || focus) return {status:"unavailable"};
    if (ref && playedReplies.has(ref)) return {status:"duplicate"};
    if (!bodyState.visible || bodyState.model !== "r21" || !bodyState.capabilities.includes("gesture"))
      return {status:"unavailable"};
    if (ref) {
      playedReplies.add(ref);
      if (playedReplies.size>64) playedReplies.delete(playedReplies.values().next().value);
    }
    const now = performance.now();
    if (value === "keep") return {status:joints?.player.start(value,side,now) ? "accepted" : "unavailable"};
    if (!pilots.includes(value) && !["nod","shake_head"].includes(value)) return {status:"refused"};
    let accepted = false;
    const report = status => {
      if (status==="accepted") accepted = true;
      performanceState = {value, side, status:status==="unknown" ? "unavailable" : status};
      if (typeof Event === "function") document.dispatchEvent?.(new Event("jade-gesture-state"));
      if (!["accepted","started"].includes(status) && accepted) onComplete?.(status);
    };
    if (!pilots.includes(value)) {
      const result = beginVoluntary({kind:"gesture",value},report);
      report(result.status);
      return result;
    }
    const ok = joints?.player.start(value, side, now, {phrase, mirror:side==="auto" && Math.random()<.5,
      notify:report});
    if (ok) {
      activity = null;
      window.JadeRooms?.interrupt?.();
      adjustRenderRate();
    }
    report(ok ? "accepted" : "unavailable");
    return {status:ok ? "accepted" : "unavailable"};
  }

  function publishBody(phase = bodyState.phase, intent = bodyState.intent) {
    const arActive = document.querySelector?.(".room")?.dataset?.arActive === "true";
    const ready = arActive ? Boolean(window.JadeARLite?.active)
      : Boolean(model && activeProfile?.id === "next" && rendererState.status === "ready");
    const next = Object.freeze({version:1, model:ready ? (arActive ? "jade-3d" : "r21") : "unavailable",
      phase:ready ? (phase === "unavailable" ? "idle" : phase) : "unavailable",
      intent:ready && Object.hasOwn(R21_MOTIONS, intent) ? intent : "neutral",
      visible:Boolean(ready && !document.hidden && (arActive ? window.JadeARLite.visible : renderRunning && onScreen && isMounted())),
      capabilities:Object.freeze(ready ? (palette?.enabled
        ? ["intent","reset",...(arActive ? ["gaze","gesture","posture"] : r21Axes)] : ["reset"]) : [])});
    if (JSON.stringify(next) === JSON.stringify(bodyState)) return;
    if (!next.visible || next.model !== bodyState.model) {
      activity = null;
      cancelVoluntary();
      joints?.player.stop(performance.now(), true);
    }
    bodyState = next;
    if (typeof Event === "function") document.dispatchEvent?.(new Event("jade-body-state"));
  }

  function localAccent(motion) {
    const Queue = window.PIXI.live2d.CubismMotionQueueManager;
    if (!Queue || !motion?.updateParameters) return null;
    // Let Cubism evaluate the original curves, fades and timing on neutral
    // channels. The base motion manager remains free to play the standing Idle.
    const queue = new Queue();
    const values = new Float32Array(LOCAL_MOTION_IDS.length);
    const channels = {
      getParameterIndex: id => LOCAL_MOTION_IDS.indexOf(id),
      getParameterValueByIndex: i => values[i],
      setParameterValueByIndex: (i, value) => { values[i] = value; },
    };
    queue.startMotion(motion, false, 0);
    return {queue, sample(seconds) {
      values.fill(0);
      values[0] = values[1] = 1;
      return queue.doUpdateMotion(channels, seconds) ? values : null;
    }};
  }

  function releaseAccent() {
    if (!r21Reply?.accent) return;
    r21Reply.accent.queue.release();
    r21Reply.accent = null;
  }

  function playObservedReply(reply, motion) {
    reply.accent = localAccent(motion);
    const duration = motion?.getDuration?.();
    // Let the identifying wink, head movement or ear flick play first.
    // Finish the handoff before Cubism's end fade drops the clip entirely.
    const end = duration > 0 ? Math.max(.80, duration - .18) : 1.10;
    reply.holdAt = end;
    reply.holdFrom = Math.max(.72, end - .52);
    if (!reply.accent) {
      reply.failed = true;
      publishBody("not_confirmed", reply.intent);
    }
  }

  function loadMotion(group, index) {
    try { return model?.internalModel?.motionManager?.loadMotion?.(group, index)?.catch?.(() => null); }
    catch (_) { return null; } // Optional motion failures must leave the model visible.
  }

  async function warmReplyMotions(mounted) {
    // Leave capacity for the scene, chat and a second device on the gateway.
    for (const group of Object.values(R21_MOTIONS)) {
      for (const index of [0, 1]) {
        if (model !== mounted) return;
        await loadMotion(group, index);
      }
    }
  }

  function canShake() {
    return activeProfile?.id === "next" && rendererState.status === "ready" &&
      renderRunning && onScreen && !document.hidden && permitsFraming();
  }

  function setShakeOffset(x, y) {
    const position = shakeLayer?.position;
    if (!position || (position.x === x && position.y === y)) return;
    position.set(x, y);
    notifyFraming();
  }

  function stopShake() {
    shakeImpulse = null;
    setShakeOffset(0, 0);
  }

  function nudgeFromShake(x, y) {
    if (!canShake() || !shakeLayer || !Number.isFinite(x) || !Number.isFinite(y) || (!x && !y)) return false;
    const layout = framingLayout();
    if (!layout) return false;
    const travel = Math.min(82, Math.min(layout.width * layout.cssX, layout.height * layout.cssY) * .19);
    shakeImpulse = {
      x:clamp(x, -1, 1), y:clamp(y, -1, 1), started:performance.now(),
      layout, travelX:travel / layout.cssX, travelY:.8 * travel / layout.cssY,
    };
    return true;
  }

  function shakeSpring(now) {
    const age = (now - shakeImpulse.started) / 1000;
    if (age >= SHAKE_DURATION || !canShake()) {
      stopShake();
      return 0;
    }
    return (1 - age / SHAKE_DURATION) ** 2 * Math.sin(27 * age);
  }

  function updateShakeLayer() {
    if (!shakeImpulse) return;
    const spring = shakeSpring(performance.now());
    if (!shakeImpulse) return;
    const {x, y, travelX, travelY, layout} = shakeImpulse;
    const shiftX = x * spring * travelX;
    const shiftY = y * spring * travelY;
    const correction = keepReachable(model.position.x + shiftX, model.position.y + shiftY, model.scale.x, layout);
    setShakeOffset(shiftX + correction.x, shiftY + correction.y);
  }

  function applyShake(core, now) {
    if (!shakeImpulse) return;
    const spring = shakeSpring(now);
    if (!shakeImpulse) return;
    // These angles drive hair and clothing in addition to the whole-avatar sway.
    const x = shakeImpulse.x * spring;
    const y = shakeImpulse.y * spring;
    core.addParameterValueById?.("ParamAngleX", 30 * x);
    core.addParameterValueById?.("ParamAngleY", 26 * y);
    core.addParameterValueById?.("ParamAngleZ", -22 * x);
    core.addParameterValueById?.("ParamBodyAngleX", 15 * x);
    core.addParameterValueById?.("ParamBodyAngleZ", -12 * x);
  }

  function easePose(progress) {
    return progress * progress * (3 - 2 * progress);
  }

  function replyPoseWeight(reply, now) {
    const progress = reply.fadeAt === null
      ? clamp((now - reply.preparedAt) / FACE_FADE_IN_MS, 0, 1)
      : clamp((reply.fadeAt + reply.exitGestureMs + FACE_FADE_OUT_MS - now) / FACE_FADE_OUT_MS, 0, 1);
    return easePose(progress);
  }

  function sampleAccentKeys(keys, age) {
    const next = keys.findIndex(([time]) => time > age);
    if (next < 0) return keys.at(-1)[1];
    if (next === 0) return keys[0][1];
    const [start, from] = keys[next - 1], [end, to] = keys[next];
    return from + (to - from) * easePose((age - start) / (end - start));
  }

  function profileSmileOpening(core, opening, mouthForm) {
    const yaw = Math.abs(core.getParameterValueById?.("ParamAngleX") ?? 0);
    const turn = easePose(clamp((yaw - 11) / 18, 0, 1));
    const smile = clamp(mouthForm / .26, 0, 1);
    // Preserve the articulation curve, with less aperture at a turned
    // smile's widest vowel. Small openings and straight-on views stay free.
    return opening * (1 - .18 * turn * smile * opening ** 2);
  }

  function earGestureAt(gesture, age, variant) {
    const keys = gesture.keys;
    const next = keys.findIndex(([time]) => time > age);
    const [fromTime, fromLeft, fromRight] = next === 0 ? [0,0,0] : keys.at(next < 0 ? -1 : next - 1);
    let left = fromLeft, right = fromRight;
    if (next >= 0) {
      const [toTime, toLeft, toRight] = keys[next];
      const weight = easePose(clamp((age - fromTime) / (toTime - fromTime), 0, 1));
      left += (toLeft - fromLeft) * weight;
      right += (toRight - fromRight) * weight;
    }
    return gesture.mirror && variant === 1 ? [right,left] : [left,right];
  }

  function bindR21MotionPlayback(mounted, idleGroup) {
    const internal = mounted.internalModel;
    const details = window.JadeR21FaceDetails?.bind(mounted);
    const manager = internal.motionManager;
    const core = internal.coreModel;
    // Cubism can allocate a virtual index for a missing ID. Only a parameter
    // in the actual MOC makes this catalogue available on older exports.
    function bindChoice(parameter, preference, catalogue) {
      const index = core.getModel?.()?.parameters?.ids?.indexOf(parameter) ?? -1;
      if (index < 0 || typeof core.setParameterValueByIndex !== "function") return null;
      const saved = window.JadePreferences?.get(preference);
      let style = catalogue.find(candidate => candidate.id === saved) || catalogue[0];
      const choice = {
        get id() { return style.id; },
        apply() { core.setParameterValueByIndex(index, style.value); },
        select(next) {
          core.setParameterValueByIndex(index, next.value);
          style = next;
          if (parameter === "ParamJadeOutfit") window.JadeDressing?.sync();
        },
      };
      choice.apply();
      return choice;
    }
    r21Hair = bindChoice("ParamJadeHairStyle", "avatarHairstyle", R21_HAIRSTYLES);
    r21Outfit = bindChoice("ParamJadeOutfit", "avatarOutfit", R21_OUTFITS);
    const detachDressing = r21Outfit && window.JadeDressing?.connect(core, r21Outfit, internal.renderer, mounted.textures?.length);
    const assets = modelLease?.joints;
    if (detachDressing && assets && window.ArticulatedMotion) {
      try { joints = window.ArticulatedMotion.attach(core,assets.data,assets.atlas); }
      catch (error) { console.warn("Articulations indisponibles", error); }
    }
    // Bind outside the dressing and gesture views so that every root follows
    // the current Cubism pose. Release the views in reverse order.
    let strands = null;
    if (r21Hair && modelLease?.hair && window.StrandMotion) {
      try { strands = window.StrandMotion.attach(core, modelLease.hair); }
      catch (error) { console.warn("Mèches indisponibles", error); }
    }
    const defaultParameters = [], headAxes = [];
    if (typeof core.getParameterDefaultValue === "function") {
      for (const id of R21_MOTION_PARAMETERS) {
        const index = core.getParameterIndex(id);
        if (index < 0 || index >= core.getParameterCount()) continue;
        const base = core.getParameterDefaultValue(index);
        if (id.startsWith("ParamAngle")) headAxes.push({index, base, saved:null});
        else defaultParameters.push([index, base]);
      }
    }
    const resetMotionParameters = () => {
      // The SDK saves the last motion's pose. Start each frame at the rig's
      // neutral values so an interrupted gesture can fade out even if the
      // incoming motion has no curve for one of its parameters.
      for (const [index, value] of defaultParameters) core.setParameterValueByIndex(index, value);
      // Discard only the angle contributed by our last saved motion frame.
      // A new tracking input is a new base pose; SDK focus is also free to
      // add its current target after this stage, before the final face draw.
      for (const axis of headAxes) {
        const current = core.getParameterValueByIndex(axis.index);
        if (current !== axis.saved) axis.base = current;
        core.setParameterValueByIndex(axis.index, axis.base);
      }
    };
    const onMotionLoaded = (group, index, motion) => {
      if (group === idleGroup && index === 0) {
        // Pixi's 0.4 adapter builds the clip but ignores Meta.Loop.
        motion.setIsLoop?.(true);
        motion.setIsLoopFadeIn?.(false);
      }
    };

    // The adapter only ticks its automatic blink on frames without a motion.
    // r21 leaves the eye curves free, so advance it during gestures as well.
    const blink = internal.eyeBlink;
    let lastBlinkUpdate = null;
    const hasParameter = id => !core.getParameterCount || core.getParameterIndex(id) < core.getParameterCount();
    const earResponses = typeof core.getParameterValueById === "function"
      ? R21_EAR_BREATH.filter(({id}) => hasParameter(id)).map(ear => ({...ear, breath:null}))
      : [];
    const hasBreath = earResponses.length > 0 && hasParameter("ParamBreath");
    let lastEarUpdate = null;
    const updateMotionEffects = () => {
      const now = performance.now();
      const delta = lastBlinkUpdate === null ? 0 : Math.min(.1, (now - lastBlinkUpdate) / 1000);
      lastBlinkUpdate = now;
      blink?.updateParameters(core, delta);
      applyShake(core, now);
      for (const axis of headAxes) axis.saved = core.getParameterValueByIndex(axis.index);
    };
    // Older MOCs share this reader. Only bind channels authored into the
    // loaded rig; Cubism can otherwise allocate virtual IDs for absent axes.
    const rawIds = core.getModel?.()?.parameters?.ids ?? [];
    const wired = (...ids) => ids.every(id => rawIds.includes(id));
    r21Axes = [];
    if (wired("ParamAngleX", "ParamEyeBallX")) r21Axes.push("gaze");
    if (wired("ParamAngleX", "ParamAngleY")) r21Axes.push("gesture");
    if (wired("ParamAngleZ", "ParamAngleY", "ParamBodyAngleZ", "ParamJadeIdleLean", "ParamJadeArmFollow"))
      r21Axes.push("posture");
    const nativePairs = Object.entries(NATIVE_FACE_PAIRS).filter(([, ids]) => ids.every(id => rawIds.includes(id)));
    const hasNativeFold = nativePairs.some(([key]) => key === "fold");
    const optional = new Set([...Object.values(NATIVE_FACE_PAIRS).flat(), ...hairAccents]);
    const blendIds = LOCAL_MOTION_IDS.filter(id => !optional.has(id) || rawIds.includes(id));
    const accentIndices = blendIds.map(id => LOCAL_MOTION_IDS.indexOf(id));
    const faceBase = new Float32Array(blendIds.length);
    const updateFace = () => {
      const now = performance.now();
      let weight = r21Reply ? replyPoseWeight(r21Reply, now) : 0;
      const upperFace = r21Reply?.upperFace;
      let accentTime = now - (r21Reply?.accentDelay || 0);
      if (r21Reply?.syncPeak && r21Reply.accentAt !== null && accentTime >= r21Reply.accentAt + PILOT_PEAK_MS) {
        const firstPeak = r21Reply.peakAt === null;
        if (firstPeak) r21Reply.peakAt = now;
        if (firstPeak || r21Reply.onPrepared || (!speaking && now - r21Reply.peakAt < PILOT_SILENT_HOLD_MS)) {
          // A slow frame must still show the wink/refusal. If audio is late,
          // keep this drawing briefly, then resume from its actual position.
          accentTime = r21Reply.accentAt + PILOT_PEAK_MS;
          r21Reply.accentDelay = now - accentTime;
        } else r21Reply.syncPeak = false;
      }
      let accent = null;
      if (r21Reply?.accent) {
        accent = r21Reply.accent.sample(accentTime / 1000);
        if (accent && r21Reply.accentAt === null) {
          r21Reply.accentAt = now;
          publishBody("started", r21Reply.intent);
        }
        if (r21Reply.accent.queue.isFinished()) releaseAccent();
      }
      const transitionStart = r21Reply?.accentAt ?? (r21Reply?.failed ? r21Reply.preparedAt : now);
      const transition = easePose(clamp((now - transitionStart) / FACE_FADE_IN_MS, 0, 1));
      if (r21Reply?.previousFace) weight = Math.min(weight, transition);
      let opening = mouth;
      if (r21Reply) {
        blendIds.forEach((id, i) => { faceBase[i] = core.getParameterValueById(id); });
      }
      if (earResponses.length) {
        // Read the same breath as the chest, after the SDK and physics. The
        // SDK restores parameters after drawing, so these offsets never stack.
        const breath = hasBreath ? core.getParameterValueById("ParamBreath") : EAR_BREATH_REST;
        const elapsed = lastEarUpdate === null ? 0 : clamp(now - lastEarUpdate, 0, 100);
        lastEarUpdate = now;
        const earStart = upperFace ? r21Reply.accentAt : null;
        // The refusal folds each ear down at its hinge on the new rig.
        // On older models, the signed follow still performs the gesture.
        const nativeRefusalFold = hasNativeFold && upperFace === R21_UPPER_FACE.angry;
        const gesture = earStart != null && !nativeRefusalFold
          ? earGestureAt(upperFace.ears, (accentTime - earStart) / 1000, r21Reply.index)
          : null;
        for (const ear of earResponses) {
          ear.breath ??= breath;
          ear.breath += (breath - ear.breath) * -Math.expm1(-elapsed / ear.delayMs);
          const physicalFollow = core.getParameterValueById(ear.id);
          const breathing = (ear.breath - EAR_BREATH_REST) * ear.gain;
          const lift = breathing + (gesture?.[ear.side] ?? 0) * weight;
          // Reserve room for the head follow, even at the peak of an accent.
          core.addParameterValueById(ear.id, lift * (1 - Math.abs(physicalFollow)));
          // A replacement captures only the departing gesture. Breathing
          // continues independently on both sides of the transition.
          if (r21Reply) faceBase[blendIds.indexOf(ear.id)] += breathing * (1 - Math.abs(physicalFollow));
        }
      }
      if (r21Reply) {
        const {index, intent, previousFace:previous, heldFace:held, permanentAxes, timing} = r21Reply;
        const previousWeight = previous ? 1 - transition : 0;
        const age = r21Reply.accentAt == null ? 0 : (accentTime - r21Reply.accentAt) / 1000;
        const holdMix = r21Reply.accentAt == null ? 0 :
          easePose(clamp((age - r21Reply.holdFrom) / (r21Reply.holdAt - r21Reply.holdFrom), 0, 1));
        const permanentMix = r21Reply.accentAt == null ? 0 : Math.max(holdMix, transition);
        const swapAge = r21Reply.exitGestureMs && r21Reply.fadeAt !== null ? now - r21Reply.fadeAt : 0;
        const originalEar = 1 - easePose(clamp(swapAge / CURIOUS_EAR_RELEASE_MS, 0, 1));
        const otherEar = easePose(clamp((swapAge - CURIOUS_EAR_RELEASE_MS) / CURIOUS_EAR_RISE_MS, 0, 1));
        const current = details?.sample(intent, index, age);
        const outgoing = r21Reply.previousDetails;
        let mouthForm = accent?.[mouthFormIndex] ?? (r21Reply.failed ? fallbackMouth[r21Reply.intent] : 0);
        if (upperFace) {
          mouthForm = upperFace.mouth + (upperFace.mouthAtFullOpen - upperFace.mouth) * mouth;
          for (const [side, prefix] of ["L","R"].entries()) {
            core.addParameterValueById("ParamBrow" + prefix + "Y", upperFace.brows[side], weight);
            core.addParameterValueById("ParamBrow" + prefix + "Angle", upperFace.browAngles[side], weight);
            core.multiplyParameterValueById("ParamEye" + prefix + "Open", upperFace.aperture[side], weight);
          }
        }
        const mouthMix = permanentAxes.has("ParamMouthForm") ? permanentMix : holdMix;
        mouthForm += (held[mouthFormIndex] - mouthForm) * mouthMix;
        if (intent === "surprised") {
          // A silent presentation can have one gasp. Pauses and the end of
          // an actual reply use the same closed lips instead of restarting it.
          opening = mouth * easePose(clamp((mouth - .04) / .045, 0, 1));
          // The held surprise catches a quiet syllable at the lips. A loud
          // vowel still articulates, and neither gesture delays the voice.
          const hold = (current?.holdLips ?? 0) * weight;
          opening *= 1 - hold * (1 - easePose(clamp((mouth - .12) / .34, 0, 1)));
          if (!speaking && !r21Reply.heardVoice) {
            opening = Math.max(opening, (current?.restOpening ?? 0) * weight);
          }
          // Use one quiet, level lip line throughout the pause. The native
          // neutral artwork has lifted corners unless MouthForm lowers them.
          const quietForm = -.70;
          mouthForm = quietForm + (mouthForm - quietForm) * easePose(clamp(opening / .16, 0, 1));
        } else {
          opening = profileSmileOpening(core, mouth, mouthForm * weight);
        }
        core.setParameterValueById("ParamMouthForm", mouthForm, weight);
        if (accent || (timing && r21Reply.accentAt !== null)) {
          blendIds.forEach((id, i) => {
            const keys = timing?.[id];
            const value = keys ? sampleAccentKeys(keys, age) : accent?.[accentIndices[i]];
            if (value === undefined) return;
            if (i < 2) core.multiplyParameterValueById(id, value, weight);
            else if (value && id !== "ParamMouthForm") {
              const room = id.startsWith("ParamAngle")
                ? clamp((30 - Math.sign(value) * faceBase[i]) / 10, 0, 1) : 1;
              core.addParameterValueById(id, value * room, weight);
            }
          });
        }
        if (upperFace && r21Reply.accentAt != null) {
          const age = (accentTime - r21Reply.accentAt) / 1000;
          for (const [key, ids] of nativePairs) {
            if (!upperFace[key]) continue;
            const [left, right] = earGestureAt(upperFace[key], age, index);
            core.addParameterValueById(ids[0], left, weight);
            core.addParameterValueById(ids[1], right, weight);
          }
        }
        // Blend the outgoing expression relative to the *current* base.
        // Multiplicative eyelid apertures let a spontaneous blink win even
        // halfway through a wink → refusal transition.
        if (!r21Reply.shownFace) {
          r21Reply.shownFace = new Float32Array(blendIds.length);
          r21Reply.shownFace[0] = r21Reply.shownFace[1] = 1;
        }
        const shown = r21Reply.shownFace;
        blendIds.forEach((id, i) => {
          const base = faceBase[i];
          const keys = timing?.[id];
          // A retimed track can finish its action beyond the original blend.
          const mix = permanentAxes.has(id) ? permanentMix : keys
            ? holdMix * easePose(clamp((age - keys.at(-1)[0]) / .14, 0, 1))
            : holdMix;
          if (mix && id !== "ParamMouthForm") {
            const value = core.getParameterValueById(id);
            let heldValue = held[accentIndices[i]] ?? 0;
            if (!hasNativeFold && upperFace === R21_UPPER_FACE.angry) {
              if (id === "ParamJadeEarFollowL") heldValue = -.86;
              if (id === "ParamJadeEarFollowR") heldValue = -.80;
            }
            if (swapAge && earTracks.includes(id)) {
              // Cubism R is the left of the image. Let it return to neutral
              // before lifting L, so the two gestures never overlap.
              heldValue = id.endsWith("R") ? heldValue * originalEar :
                held[LOCAL_MOTION_IDS.indexOf(id.slice(0,-1) + "R")] * otherEar;
            }
            const offset = i < 2 ? base * (heldValue - 1) : heldValue;
            core.setParameterValueById(id, value + (base + offset * weight - value) * mix);
          }
          if (previousWeight) {
            const delta = i < 2 ? base * (previous[i] - 1) : previous[i];
            core.addParameterValueById(id, delta, previousWeight);
          }
          const value = core.getParameterValueById(id);
          if (i >= 2) shown[i] = value - base;
          else if (base > .0001) shown[i] = value / base;
        });
        if (details) {
          const displayed = r21Reply.shownDetails ??= {};
          for (const key of ["wide", "round", "quietLine", "tear", "depth"]) {
            displayed[key] = (current?.[key] ?? 0) * weight + (outgoing?.[key] ?? 0) * previousWeight;
          }
          details.set(displayed, {jawOpening:opening, leftOpen:core.getParameterValueById("ParamEyeLOpen"),
            rightOpen:core.getParameterValueById("ParamEyeROpen")});
        }
        if (!previousWeight) {
          r21Reply.previousFace = null;
          r21Reply.previousDetails = null;
        }
      }
      if (details && !r21Reply) details.set(null);
      // Apply after the facial pose and before Cubism's single vertex update.
      if (voluntary.size) applyVoluntary(core, now);
      else if (activity) idleAttention(core, now);
      let jx = 0, jy = 0;
      if (joints) {
        const tight = standingCamera && standingCamera.width*mounted.scale.x > target.clientWidth*1.52;
        joints.step(now, speaking, !!tight);
        [jx, jy] = joints.player.inertia;
        if (jx || jy) {
          for (const id of hairAccents) if (rawIds.includes(id)) {
            const response = id.endsWith("Ahoge") ? .21*jy : .2*jx+(id.endsWith("L") ? .11 : -.11)*jy;
            core.addParameterValueById?.(id,response);
          }
        }
      }
      const drag = touchSpeed ? clamp(1 - (now - touchSpeed.time - 44) / 120, 0, 1) : 0;
      const dx = (touchSpeed?.x ?? 0)*drag, dy = (touchSpeed?.y ?? 0)*drag;
      if (strands) {
        const bob = r21Hair.id === "floral-long-bob";
        if (bob) {
          const yaw = core.getParameterValueById("ParamAngleX");
          const tilt = core.getParameterValueById("ParamAngleZ");
          const roll = core.getParameterValueById("ParamBodyAngleZ");
          const lean = core.getParameterValueById("ParamJadeIdleLean");
          // Shake already moves the head. Touch translation and gesture
          // momentum are independent of those parameters on the web.
          strands.rig.step(now, true,
            .029*yaw + .018*tilt + .024*core.getParameterValueById("ParamBodyAngleX")
              + .55*core.getParameterValueById("ParamJadeWeightShift") + .36*lean + .4*jx + .85*dx,
            -.031*core.getParameterValueById("ParamAngleY") - .15*core.getParameterValueById("ParamBreath")
              + .47*jy + .8*dy,
            .033*tilt + .021*roll, yaw/30, .00873*tilt + .0031*roll + .14*lean);
        } else strands.rig.step(now, false);
      }
      if (detachDressing && window.JadeDressing?.motion) {
        const spring = shakeImpulse ? shakeSpring(now) : 0;
        const sx = (shakeImpulse?.x ?? 0)*spring, sy = (shakeImpulse?.y ?? 0)*spring;
        window.JadeDressing.motion(now,
          clamp(dx + sx + jx, -1, 1),
          clamp(dy + sy + jy, -1, 1), sx, sy);
      }
      core.setParameterValueById("ParamMouthOpenY", opening);
      const prepared = r21Reply?.onPrepared;
      // updateFace runs during the actual model draw. Resolve a Live cue
      // after its pose has blended in and the local Cubism accent is underway.
      if (prepared && r21Reply.fadeAt === null && weight >= .99) {
        const age = r21Reply.accentAt === null ? 0 : accentTime - r21Reply.accentAt;
        if (r21Reply.accentAt === null || age < (upperFace ? 230 : 60)) return;
        if (upperFace === R21_UPPER_FACE.playful &&
            core.getParameterValueById("ParamEyeLOpen") - core.getParameterValueById("ParamEyeROpen") < .3) return;
        r21Reply.onPrepared = null;
        prepared();
      }
    };
    internal.eyeBlink = undefined;
    internal.on?.("beforeMotionUpdate", resetMotionParameters);
    internal.on?.("afterMotionUpdate", updateMotionEffects);
    internal.on?.("beforeModelUpdate", updateFace);
    const clip = core.getModel?.()?.parameters?.ids?.indexOf("ParamJadeHairAccessory") ?? -1;
    const applyClip = () => {
      const mode = window.JadePreferences?.get("avatarDecoration", "auto") ?? "auto";
      const rose = mode === "auto" ? outfit?.id === "rose" : mode === "rose";
      core.setParameterValueByIndex(clip, rose ? 2 : mode === "daisy" ? 1 : 0);
    };
    const hair = r21Hair;
    if (hair) internal.on?.("beforeModelUpdate", hair.apply);
    // Apply after motions and physics. A clothing event is never interpolated.
    const outfit = r21Outfit;
    if (outfit) internal.on?.("beforeModelUpdate", outfit.apply);
    if (clip >= 0) internal.on?.("beforeModelUpdate", applyClip);
    manager?.on?.("motionLoaded", onMotionLoaded);
    return () => {
      touchSpeed = null;
      strands?.destroy();
      joints?.destroy();
      joints = performanceState = null;
      detachDressing?.();
      details?.destroy();
      internal.off?.("beforeMotionUpdate", resetMotionParameters);
      internal.off?.("afterMotionUpdate", updateMotionEffects);
      internal.off?.("beforeModelUpdate", updateFace);
      if (hair) internal.off?.("beforeModelUpdate", hair.apply);
      if (outfit) internal.off?.("beforeModelUpdate", outfit.apply);
      if (clip >= 0) internal.off?.("beforeModelUpdate", applyClip);
      manager?.off?.("motionLoaded", onMotionLoaded);
    };
  }

  function applyExpression(expression) {
    if (!model || activeProfile?.id === "next" || !activeProfile?.classicIntents) return;
    try {
      if (expression === "Neutral") {
        model.internalModel?.motionManager?.expressionManager?.resetExpression?.();
        return;
      }
      if (typeof model.expression === "function") {
        const operation = model.expression(expression);
        return operation?.catch?.(() => false) ?? operation;
      }
    } catch (_) {
      // A missing expression/SDK is optional: chat and voice must keep working.
    }
  }

  function clearReplyTimers() {
    if (resetTimer !== null) clearTimeout(resetTimer);
    if (motionTimer !== null) clearTimeout(motionTimer);
    resetTimer = motionTimer = null;
  }

  function returnToIdle() {
    clearReplyTimers();
    pendingIntent = "neutral";
    releaseAccent();
    r21Reply = null;
    mood.textContent = "Jade est attentive.";
    applyExpression("Neutral");
    publishBody("idle", "neutral");
  }

  function stopReplyMotion() {
    const state = model?.internalModel?.motionManager?.state;
    if (r21Reply && state?.isActive?.(r21Reply.group, r21Reply.index)) {
      playMotion(activeProfile.idleMotion, 0, FORCE_MOTION);
    }
  }

  function startReplyMotion(delayMs = 0) {
    const reply = r21Reply;
    if (!reply || reply.motionStarted || motionTimer !== null) return;
    const start = () => {
      motionTimer = null;
      if (r21Reply !== reply) return;
      reply.motionStarted = true;
      reply.startedAt = performance.now();
      if (window.JadeARLite?.active) return;
      if (reply.motionReady) {
        // Reserving a motion in the SDK before its download ends can leave
        // a delayed gesture queued behind an Idle that is already playing.
        void reply.motionReady.then(motion => {
          if (r21Reply !== reply || reply.fadeAt !== null) return;
          playObservedReply(reply, motion);
        });
      } else {
        playObservedReply(reply);
      }
    };
    if (delayMs > 0) motionTimer = setTimeout(start, delayMs);
    else start();
  }

  function finishReply(hadAudio) {
    const reply = r21Reply;
    if (!reply) return;
    if (hadAudio) reply.heardVoice = true;
    if (resetTimer !== null) return;
    startReplyMotion();
    const hold = hadAudio ? FACE_AFTER_AUDIO_MS : FACE_TEXT_MS;
    resetTimer = setTimeout(() => {
      if (r21Reply !== reply) return;
      reply.fadeAt = performance.now();
      stopReplyMotion();
      resetTimer = setTimeout(returnToIdle, reply.exitGestureMs + FACE_FADE_OUT_MS);
    }, hold);
  }

  function isMounted() {
    return target.isConnected !== false &&
      (typeof target.getClientRects !== "function" || target.getClientRects().length > 0);
  }

  function cancelPendingVisibilityPause() {
    if (visibilityPauseTimer !== null) {
      clearTimeout(visibilityPauseTimer);
      visibilityPauseTimer = null;
    }
  }

  function stopRendering() {
    stopShake();
    cancelPendingVisibilityPause();
    if (!pixi || !pixi.ticker) return;
    if (renderRunning) {
      renderRunning = false;
      pixi.ticker.stop();
      resumeFromPause = hasStartedRendering;
    }
    if (model && typeof model.autoUpdate === "boolean") model.autoUpdate = false;
    publishBody();
  }

  function syncRenderVisibility() {
    if (!pixi || !pixi.ticker) return;
    // Hard stops must be immediate. Backgrounded tabs can throttle timers;
    // detached/hidden surfaces should never spend GPU time during the grace period.
    const hardHidden = document.hidden || !isMounted() || document.querySelector?.(".room")?.dataset?.arActive === "true";
    const visible = Boolean(model && !hardHidden && onScreen);
    publishBody();
    if (visible) {
      cancelPendingVisibilityPause();
      if (renderRunning) return;
      if (resumeFromPause) {
        if (!r21Reply) returnToIdle();
        resumeFromPause = false;
      }
      if (typeof model.autoUpdate === "boolean") model.autoUpdate = true;
      renderRunning = true;
      hasStartedRendering = true;
      adjustRenderRate();
      pixi.ticker.start();
      publishBody();
      return;
    }
    if (hardHidden || !renderRunning || !model) {
      stopRendering();
      return;
    }
    // Soft viewport occlusion: a single grace timer avoids stop/start storms
    // on touch scrolls and temporary layout shifts. It is NOT a second ticker.
    if (visibilityPauseTimer !== null) return;
    visibilityPauseTimer = setTimeout(() => {
      visibilityPauseTimer = null;
      if (renderRunning && (document.hidden || !isMounted() || !onScreen)) {
        stopRendering();
      }
    }, VIEWPORT_PAUSE_DELAY_MS);
  }

  document.addEventListener("visibilitychange", syncRenderVisibility);
  document.querySelector?.(".room")?.addEventListener?.("jade-room-changed", () => resize());
  room?.addEventListener?.("jade-ar-changed", () => {
    if (!window.JadeARLite?.active && r21Reply?.motionStarted && r21Reply.accentAt === null) {
      // Rejoin a gesture started in AR at its current age when Cubism resumes.
      r21Reply.accentAt = r21Reply.startedAt;
      r21Reply.holdFrom = 0;
      r21Reply.holdAt = FACE_FADE_IN_MS / 1000;
    }
    resize();
    syncRenderVisibility();
    publishBody(r21Reply ? (window.JadeARLite?.active || !r21Reply.motionStarted ? "accepted" : "started") : "idle", pendingIntent);
  });
  room?.addEventListener?.("jade-ar-visibility", () => publishBody());
  if (typeof IntersectionObserver === "function") {
    visibilityObserver = new IntersectionObserver(([entry]) => {
      onScreen = Boolean(entry?.isIntersecting);
      syncRenderVisibility();
    }, {threshold: .01});
    visibilityObserver.observe(target);
  }

  function releaseLocalPage() {
    if (!localPage) return;
    const {mounted, choice, texture} = localPage;
    localPage = null;
    if (mounted.textures.at(-1) === texture) mounted.textures.pop();
    window.JadeDressing?.dropLocal();
    if (model === mounted) r21Outfit?.select(choice);
    texture.destroy(true);
  }

  const avatar = {
    resize: () => resize(),
    selectModel,
    getTouchFrame, isModelAt, moveView, zoomView, resetView,
    nudgeFromShake, stopShake,
    get state() { return rendererState; },
    get hairstyles() { return !window.JadeARLite?.active && rendererState.status === "ready" && r21Hair ? R21_HAIRSTYLES : NO_HAIRSTYLES; },
    get hairstyle() { return this.hairstyles.length ? r21Hair.id : null; },
    setHairstyle(id) {
      const style = this.hairstyles.find(candidate => candidate.id === id);
      if (!style) return false;
      r21Hair.select(style);
      window.JadePreferences?.set("avatarHairstyle", id);
      return true;
    },
    get outfits() {
      if (window.JadeARLite?.active || rendererState.status !== "ready" || !r21Outfit) return NO_OUTFITS;
      return localAvailable ? LOCAL_MENU : OUTFIT_MENU;
    },
    get outfit() { return this.outfits.length ? r21Outfit.id : null; },
    setOutfit(id, garments = null) {
      if (!this.outfits.length) return false;
      const choice = R21_OUTFITS.find(candidate => candidate.id === id);
      if (!choice) return false;
      releaseLocalPage();
      window.JadePreferences?.set("avatarGarments", garments);
      r21Outfit.select(choice);
      window.JadePreferences?.set("avatarOutfit", id);
      return true;
    },
    allowLocalOutfit(moc) {
      localAvailable = Boolean(moc && this.outfits.length && modelLease?.mocSha === moc &&
        model?.textures?.[LOCAL_PAGE]?.valid);
      if (!localAvailable) releaseLocalPage();
      return localAvailable;
    },
    useLocalOutfit(image, moc, section = "outfit") {
      if (!localAvailable || localPage || !this.outfits.length || modelLease?.mocSha !== moc ||
          image.naturalWidth !== 2048 || image.naturalHeight !== 2048) return false;
      const choice = R21_OUTFITS.find(item => item.id === r21Outfit.id);
      if (model.textures.length <= LOCAL_PAGE) return false;
      // Private decoded pixels have no URL in Pixi's shared texture cache.
      const texture = new window.PIXI.Texture(new window.PIXI.BaseTexture(image));
      if (!texture.valid) { texture.destroy(true); return false; }
      // Index 4 stays public. Only the chosen panels sample the temporary page.
      if (window.JadeDressing?.ready) {
        window.JadeDressing.startLocal(section);
        localPage = {mounted:model, choice, texture};
        model.textures.push(texture);
      } else {
        texture.destroy(true);
        return false;
      }
      r21Outfit.select(LOCAL_CHOICE);
      return true;
    },
    performGesture,
    get bodyState() {
      if (!joints || bodyState.model!=="r21" || !bodyState.capabilities.includes("gesture")) return bodyState;
      return {...bodyState, jointMotion:true, performance:performanceState || undefined};
    },
    get arMotionState() {
      const reply = r21Reply?.motionStarted ? r21Reply : null;
      return {
        clip:reply ? reply.group + (reply.index ? "_B" : "_A") : "Idle",
        sequence:reply?.sequence ?? 0, startedAt:reply?.startedAt, returnAt:reply?.fadeAt,
        phase:reply ? (reply.fadeAt === null ? "playing" : "return") : "idle",
        voluntary:window.JadeARLite?.active ? voluntaryPose(performance.now(), "jade-3d") : null,
        heldFace:reply && R21_HELD_FACE[reply.intent][reply.index], speaking, mouthOpen:mouth,
      };
    },
    arFrameRendered(sequence) {
      const reply = r21Reply;
      if (!reply || !window.JadeARLite?.active || reply.sequence !== sequence ||
          !reply.motionStarted || reply.fadeAt !== null || reply.arShown) return;
      const age = performance.now() - reply.startedAt;
      if (age < (reply.upperFace ? 230 : 60)) return;
      reply.arShown = true;
      const prepared = reply.onPrepared;
      reply.onPrepared = null;
      publishBody("started", reply.intent);
      prepared?.();
    },
    get bodyCapabilities() { return [...bodyState.capabilities]; },
    get ready() { return Boolean(model); },
    get usesSeatedBody() { return Boolean(model && activeProfile?.presentation === "seated"); },
    get canIsolateHead() { return Boolean(headIsolation); },
    get canComposeSeated() {
      return Boolean(this.usesSeatedBody && pixi && headIsolation?.canLayerHair &&
        window.PIXI?.Sprite?.from && window.PIXI?.Container);
    },
    prepareSeatedComposition(image) {
      if (seatedComposition) return true;
      if (!this.canComposeSeated || !image?.naturalWidth || !image?.naturalHeight) return false;
      const PIXI = window.PIXI;
      let back = null;
      let seatedBody = null;
      let previousRender = null;
      let previousDraw = null;
      try {
        // An already loaded HTML image can have a temporarily unuploaded Pixi
        // texture. Let Pixi upload it on the next frame rather than aborting.
        seatedBody = PIXI.Sprite.from(image);
        if (!seatedBody.texture) throw new Error("Seated body texture unavailable");
        back = new PIXI.Container();
        previousRender = model._render;
        previousDraw = model.internalModel.draw;
        const originalRender = previousRender.bind(model);
        const originalDraw = previousDraw.bind(model.internalModel);
        function gracefulFallback(error) {
          console.warn("Jade seated compositor disabled; static body retained:", error);
          const room = document.querySelector?.(".room");
          if (room) room.dataset.seatedCompositor = "false";
          if (seatedComposition) {
            seatedComposition.back.visible = false;
            seatedComposition.body.visible = false;
          }
        }
        let pass = null;
        // A single Cubism model is animated once; only its output is rendered
        // twice. The opacity mask runs AFTER its normal physics/motion update.
        model.internalModel.draw = gl => pass
          ? headIsolation.drawPass(pass, () => originalDraw(gl))
          : originalDraw(gl);
        function renderPass(renderer, name) {
          pass = name;
          try { originalRender(renderer); }
          finally { pass = null; }
        }
        back._render = renderer => {
          if (!isSeatedLayered()) return;
          try {
            model.updateTransform();
            renderPass(renderer, "rear");
          } catch (error) { gracefulFallback(error); }
        };
        model._render = renderer => {
          if (!isSeatedLayered()) {
            originalRender(renderer);
            return;
          }
          try { renderPass(renderer, "front"); }
          catch (error) {
            gracefulFallback(error);
            originalRender(renderer);
          }
        };
        back.visible = false;
        seatedBody.visible = false;
        pixi.stage.addChildAt(back, 0);
        pixi.stage.addChildAt(seatedBody, 1);
        const composedModel = model;
        seatedComposition = {back, body: seatedBody, restore() {
          composedModel._render = previousRender;
          composedModel.internalModel.draw = previousDraw;
        }};
        return true;
      } catch (error) {
        let cleanupFailed = false;
        const clean = action => { try { action(); } catch (_) { cleanupFailed = true; } };
        clean(() => { if (previousRender) model._render = previousRender; });
        clean(() => { if (previousDraw) model.internalModel.draw = previousDraw; });
        clean(() => back?.parent?.removeChild(back));
        clean(() => seatedBody?.parent?.removeChild(seatedBody));
        clean(() => back?.destroy?.({children:true}));
        clean(() => seatedBody?.destroy?.({texture:true, baseTexture:true}));
        if (cleanupFailed) blockAfterCleanupFailure();
        console.warn("Seated Jade compositor:", error);
        return false;
      }
    },
    setMouth(value) {
      mouth = Number.isFinite(value) ? Math.max(0, Math.min(1, value)) : 0;
    },
    setOccupation,
    setSpeaking(value) {
      if (value && !speaking) {
        activity = null;
        window.JadeRooms?.interrupt?.();
      }
      speaking = Boolean(value);
      if (speaking && r21Reply) r21Reply.heardVoice = true;
      if (!window.JadeARLite?.active && activeProfile?.id !== "next" && !speaking && pendingIntent !== "neutral") returnToIdle();
      if (speaking && r21Reply?.fadeAt === null && resetTimer !== null) {
        clearTimeout(resetTimer);
        resetTimer = null;
      }
    },
    startReplyMotion, finishReply,
    applyBodyCommand(command, options = {}) {
      if (!command || command.version !== 1 || typeof command.kind !== "string" ||
          typeof command.value !== "string") return {status:"refused"};
      // Match the portable vocabulary. Unsupported valid commands and
      // malformed commands are different; neither may trigger an animation.
      const values = {reset:["neutral"], gaze:["left","right","center"],
        gesture:[...pilots,"nod","shake_head"], posture:["sit","stand","rest"],
        movement:["approach","step_back","stop"]};
      const valid = command.kind === "intent" ? Object.hasOwn(R21_MOTIONS, command.value)
        : Object.hasOwn(values, command.kind) && values[command.kind].includes(command.value);
      if (!valid) return {status:"refused"};
      if (!bodyState.capabilities.includes(command.kind)) return {status:"unavailable"};
      if (command.kind==="gesture" && pilots.includes(command.value)) return performGesture(command, options);
      if (["gaze", "gesture", "posture"].includes(command.kind))
        return beginVoluntary(command, options.onComplete, options.focus);
      if (command.kind === "reset") {
        cancelVoluntary();
        this.resetIntent();
        return {status:"accepted"};
      }
      return {status:this.setIntent(command.value, options) ? "accepted" : "unavailable"};
    },
    resetIntent({keepGesture = false} = {}) {
      if (!keepGesture) joints?.player.stop(performance.now());
      stopReplyMotion();
      returnToIdle();
    },
    setIntent(label, {deferMotion = false, variant, onPrepared} = {}) {
      activity = null;
      window.JadeRooms?.interrupt?.();
      pendingIntent = label;
      if (!palette?.enabled) return;
      const key = Object.hasOwn(palette.intents, label) ? label : "neutral";
      const reactions = palette.intents[key];
      if (!Array.isArray(reactions) || !reactions.length) return;
      const r21 = activeProfile?.id === "next" || window.JadeARLite?.active;
      let index = counts[key] || 0;
      if (r21) {
        const requested = ["A", "B"].indexOf(variant);
        index = requested >= 0 ? requested : Math.floor(Math.random() * 2);
      }
      if (!r21) counts[key] = index + 1;
      const choice = reactions[index % reactions.length];
      if (!choice || typeof choice.text !== "string") return;
      clearReplyTimers();
      if (r21) {
        const group = R21_MOTIONS[key];
        const upperFace = R21_UPPER_FACE[key]?.index === index ? R21_UPPER_FACE[key] : null;
        const previousFace = r21Reply?.shownFace ?? r21Reply?.previousFace;
        const previousDetails = r21Reply?.shownDetails;
        releaseAccent();
        r21Reply = {group, index, sequence:++replySequence, intent:key, previousDetails, heldFace:heldFace(key,index),
          permanentAxes:new Set(R21_PERMANENT_AXES[key]?.[index]),
          timing:key === "surprised" ? surpriseEars[index] : R21_ACCENT_TIMING[key]?.[index],
          exitGestureMs:key === "curious" && index === 0 ? CURIOUS_EAR_SWAP_MS : 0,
          upperFace, previousFace, shownFace:null, accentAt:null, accent:null, onPrepared,
          syncPeak:Boolean(upperFace && onPrepared), peakAt:null, accentDelay:0,
          preparedAt:performance.now(), fadeAt:null, motionStarted:false, heardVoice:speaking,
          motionReady:window.JadeARLite?.active ? null : loadMotion(group, index)};
        mood.textContent = R21_CAPTIONS[key];
        publishBody("accepted", key);
        if (!deferMotion) startReplyMotion();
        return true;
      }
      mood.textContent = choice.text;
      applyExpression(choice.expression);
      resetTimer = setTimeout(() => { if (!speaking) returnToIdle(); }, 12000);
      return false;
    },
  };
  window.JadeAvatar = avatar;

  function isSeated() {
    const room = document.querySelector?.(".room");
    return activeProfile?.presentation === "seated" && room?.dataset.room === "bedroom" &&
      room?.dataset.seatedReady === "true";
  }

  function isSeatedLayered() {
    const room = document.querySelector?.(".room");
    return isSeated() && room?.dataset.seatedCompositor === "true";
  }

  // Neutral eye centres and eye spacing measured in the two shipped moc3 exports.
  const CLASSIC_CAMERA = {width:3840, height:4160, eyeX:1745, eyeY:871, eyeSpacing:365};
  const R21_EYES = {y:761 / 5000, spacing:289 / 3840};
  // Solid areas of the published r21 canvas, in fractions of its width and height.
  const R21_GRAB_AREAS = [
    [.50, .15, .125, .12], [.50, .30, .110, .09], [.50, .48, .15, .11],
    [.447, .73, .039, .19], [.543, .73, .039, .19],
  ];
  const R21_GRAB_DRAWABLES = new Set([
    "JAD_R21_HAIR_AHOGE", "JAD_R21_RESTORED_HAIR_CAP", "JAD_R21_RESTORED_HAIR_BACK",
    "JAD_R21_RESTORED_HAIR_LOCK_R", "JAD_R21_RESTORED_HAIR_LOCK_L",
    "JAD_R21_BOB_BACK", "JAD_R21_BOB_LOCK_L", "JAD_R21_BOB_LOCK_R", "JAD_R21_BOB_BOW",
    "JAD_R21_RESTORED_EAR_R", "JAD_R21_RESTORED_EAR_L", "JAD_R21_RESTORED_FACE",
    "JAD_R21_RESTORED_NECK", "JAD_R21_RESTORED_TORSO", "JAD_R21_ARM_L_WHOLE", "JAD_R21_ARM_R_WHOLE",
    "JAD_R21_RESTORED_SKIRT", "JAD_R21_LEG_FOOT_L_CONTINUOUS", "JAD_R21_LEG_FOOT_R_CONTINUOUS",
  ]);
  const clamp = (value, minimum, maximum) => Math.max(minimum, Math.min(maximum, value));

  function permitsFraming() {
    const shell = document.querySelector?.(".shell");
    return shell?.dataset.view === "home" || shell?.classList.contains("is-room-only");
  }

  function framingLayout() {
    const canvas = target.getBoundingClientRect?.();
    const scene = room?.getBoundingClientRect?.();
    if (!canvas?.width || !canvas.height || !scene?.width || !scene.height ||
        !target.clientWidth || !target.clientHeight) return null;
    const cssX = canvas.width / target.clientWidth;
    const cssY = canvas.height / target.clientHeight;
    const left = (Math.max(0, scene.left, canvas.left) - canvas.left) / cssX;
    const top = (Math.max(0, scene.top, canvas.top) - canvas.top) / cssY;
    const right = (Math.min(window.innerWidth || Infinity, scene.right, canvas.right) - canvas.left) / cssX;
    const bottom = (Math.min(window.innerHeight || Infinity, scene.bottom, canvas.bottom) - canvas.top) / cssY;
    if (right <= left || bottom <= top) return null;
    return {canvas, cssX, cssY, left, top, right, bottom, width: right - left, height: bottom - top};
  }

  function activeFramingLayout() {
    if (!standingCamera || rendererState.status !== "ready" || activeProfile?.id !== "next" ||
        !permitsFraming() || document.hidden) return null;
    return framingLayout();
  }

  function notifyFraming() {
    if (typeof Event === "function") room?.dispatchEvent?.(new Event("jade-avatar-framing"));
  }

  function keepReachable(x, y, scale, layout) {
    // A bounding box could leave only an empty corner on screen. Keep a solid part within reach.
    const insetX = Math.min(30, layout.width / 2);
    const insetY = Math.min(30, layout.height / 2);
    const correction = {x:0, y:0};
    let nearest = Infinity;
    for (const [anchorX, anchorY] of R21_GRAB_AREAS) {
      const px = x + (anchorX - .5) * standingCamera.width * scale;
      const py = y + (anchorY - .5) * standingCamera.height * scale;
      const dx = clamp(px, layout.left + insetX, layout.right - insetX) - px;
      const dy = clamp(py, layout.top + insetY, layout.bottom - insetY) - py;
      const distance = Math.hypot(dx, dy);
      if (distance < nearest) {
        nearest = distance;
        correction.x = dx;
        correction.y = dy;
      }
    }
    return correction;
  }

  function applyFraming(layout, commit = false) {
    const base = standingCamera;
    let {x, y, scale} = base;
    if (layout && (framing.x || framing.y || framing.zoom !== 1)) {
      x += framing.x * layout.width;
      y += framing.y * layout.height;
      scale *= framing.zoom;
      const correction = keepReachable(x, y, scale, layout);
      x += correction.x;
      y += correction.y;
      if (commit) {
        framing.x = (x - base.x) / layout.width;
        framing.y = (y - base.y) / layout.height;
      }
    }
    model.scale.set(scale);
    model.position.set(x, y);
    notifyFraming();
  }

  function getTouchFrame(layout = activeFramingLayout()) {
    if (!layout) return null;
    const {canvas, cssX, cssY} = layout;
    const {width, height} = standingCamera;
    const scale = model.scale.x;
    const x = model.position.x + (shakeLayer?.position.x ?? 0);
    const y = model.position.y + (shakeLayer?.position.y ?? 0);
    // The interaction surface covers the painted character, including the hair's
    // movement margin. The actual contact is checked against visible triangles.
    const reach = joints?.player.run || joints?.player.previous ? .43 : .22;
    const left = Math.max(layout.left, x - reach * width * scale);
    const top = Math.max(layout.top, y - .50 * height * scale);
    const right = Math.min(layout.right, x + reach * width * scale);
    const bottom = Math.min(layout.bottom, y + .46 * height * scale);
    if (right <= left || bottom <= top) return null;
    return {left: canvas.left + left * cssX, top: canvas.top + top * cssY,
      right: canvas.left + right * cssX, bottom: canvas.top + bottom * cssY};
  }

  function pointInMesh(x, y, vertices, indices) {
    for (let i = 0; i + 2 < indices.length; i += 3) {
      const a = indices[i] * 2, b = indices[i + 1] * 2, c = indices[i + 2] * 2;
      const ax = vertices[a], ay = vertices[a + 1];
      const abx = vertices[b] - ax, aby = vertices[b + 1] - ay;
      const acx = vertices[c] - ax, acy = vertices[c + 1] - ay;
      const area = abx * acy - aby * acx;
      if (!area) continue;
      const u = ((x - ax) * acy - (y - ay) * acx) / area;
      const v = (abx * (y - ay) - aby * (x - ax)) / area;
      if (u >= 0 && v >= 0 && u + v <= 1) return true;
    }
    return false;
  }

  function isModelAt(clientX, clientY) {
    const layout = activeFramingLayout();
    const frame = getTouchFrame(layout);
    if (!frame || !Number.isFinite(clientX) || !Number.isFinite(clientY) ||
        clientX < frame.left || clientX > frame.right || clientY < frame.top || clientY > frame.bottom) return false;
    const scale = model.scale.x;
    const x = ((clientX - layout.canvas.left) / layout.cssX - model.position.x - (shakeLayer?.position.x ?? 0))
      / (standingCamera.width * scale);
    const y = ((clientY - layout.canvas.top) / layout.cssY - model.position.y - (shakeLayer?.position.y ?? 0))
      / (standingCamera.height * scale);
    const cubism = model.internalModel?.coreModel?.getModel?.();
    const {canvasinfo, drawables} = cubism || {};
    if (canvasinfo?.PixelsPerUnit && drawables?.ids && drawables.indices && drawables.vertexPositions && drawables.opacities) {
      const meshX = x * canvasinfo.CanvasWidth / canvasinfo.PixelsPerUnit;
      const meshY = -y * canvasinfo.CanvasHeight / canvasinfo.PixelsPerUnit;
      if (joints?.player.run || joints?.player.previous) {
        const core = model.internalModel.coreModel;
        for (const i of joints.touch) {
          if (core.getDrawableDynamicFlagIsVisible(i) && core.getDrawableOpacity(i)>.08 &&
              pointInMesh(meshX, meshY, core.getDrawableVertices(i), core.getDrawableVertexIndices(i))) return true;
        }
      }
      let knownModel = false;
      for (let i = 0; i < drawables.ids.length; i++) {
        if (!R21_GRAB_DRAWABLES.has(drawables.ids[i])) continue;
        knownModel = true;
        const vertices = drawables.vertexPositions[i], indices = drawables.indices[i];
        if (drawables.opacities[i] > .08 && vertices?.length && indices?.length &&
            pointInMesh(meshX, meshY, vertices, indices))
          return true;
      }
      if (knownModel) return false;
    }
    // Portable r21 bundles may use other drawable names. Use the calibrated
    // solid areas for those bundles rather than accepting the blank canvas.
    return R21_GRAB_AREAS.some(([cx, cy, rx, ry]) => ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1);
  }

  function moveView(dx, dy) {
    const layout = activeFramingLayout();
    if (!layout || !Number.isFinite(dx) || !Number.isFinite(dy)) return false;
    const shownX = model.position.x + (shakeLayer?.position.x ?? 0);
    const shownY = model.position.y + (shakeLayer?.position.y ?? 0);
    stopShake();
    const time = performance.now();
    const dt = clamp(time - (touchSpeed?.time ?? (time-16)), 12, 80);
    const vx = dx / (layout.cssX * layout.width), vy = dy / (layout.cssY * layout.height);
    const scale = 1 / Math.max(dt * .0022, Math.hypot(vx, vy));
    touchSpeed = {time, x:vx*scale, y:vy*scale};
    framing.x = (shownX - standingCamera.x + dx / layout.cssX) / layout.width;
    framing.y = (shownY - standingCamera.y + dy / layout.cssY) / layout.height;
    applyFraming(layout, true);
    return true;
  }

  function zoomView(factor, clientX, clientY) {
    const layout = activeFramingLayout();
    if (!layout || !Number.isFinite(factor) || factor <= 0 ||
        !Number.isFinite(clientX) || !Number.isFinite(clientY)) return false;
    const zoom = clamp(framing.zoom * factor, .45, 2.5);
    const ratio = zoom / framing.zoom;
    if (ratio === 1) return true;
    const shownX = model.position.x + (shakeLayer?.position.x ?? 0);
    const shownY = model.position.y + (shakeLayer?.position.y ?? 0);
    stopShake();
    const x = (clientX - layout.canvas.left) / layout.cssX;
    const y = (clientY - layout.canvas.top) / layout.cssY;
    framing.x = (x + (shownX - x) * ratio - standingCamera.x) / layout.width;
    framing.y = (y + (shownY - y) * ratio - standingCamera.y) / layout.height;
    framing.zoom = zoom;
    applyFraming(layout, true);
    return true;
  }

  function resetView() {
    if (!activeFramingLayout()) return false;
    stopShake();
    framing = {x:0, y:0, zoom:1};
    applyFraming(null);
    return true;
  }

  function placeModel(scale, x, y, width, height) {
    if (activeProfile?.id === "next") {
      const nextScale = scale * CLASSIC_CAMERA.eyeSpacing / (width * R21_EYES.spacing);
      // Align the eyes on the old camera's plane while keeping the standing rig's proportions.
      x += scale * (CLASSIC_CAMERA.eyeX - CLASSIC_CAMERA.width / 2);
      y += scale * (CLASSIC_CAMERA.eyeY - CLASSIC_CAMERA.height / 2)
        - nextScale * height * (R21_EYES.y - .5);
      const layout = permitsFraming() ? framingLayout() : null;
      const fitting = window.JadeDressing?.camera(layout);
      const slot = fitting ? room.dataset.fitting : "";
      if (slot !== fittingSlot) {
        if (!fittingSlot) savedFraming = framing;
        framing = slot ? {x:0, y:0, zoom:1} : savedFraming;
        if (!slot) savedFraming = null;
        fittingSlot = slot;
      }
      standingCamera = fitting ? {...fitting, width, height} : {x, y, scale:nextScale, width, height};
      applyFraming(layout);
      return;
    }
    model.scale.set(scale);
    model.position.set(x, y);
  }

  function resize() {
    if (!pixi || !model) return;
    stopShake();
    const width = Math.max(1, target.clientWidth);
    const height = Math.max(1, target.clientHeight);
    pixi.renderer.resize(width, height);
    const naturalWidth = Math.max(model.width / (model.scale.x || 1), 1);
    const naturalHeight = Math.max(model.height / (model.scale.y || 1), 1);
    const r21 = activeProfile?.id === "next";
    const standingPortrait = r21 && ["bedroom", "kitchen", "living", "dressing"].includes(room?.dataset.room);
    // The lifted standing avatar can render beyond its camera frame down to the room edge.
    const cameraViewportHeight = standingPortrait ? target.parentElement?.clientHeight || height : height;
    const cameraWidth = r21 ? CLASSIC_CAMERA.width : naturalWidth;
    const cameraHeight = r21 ? CLASSIC_CAMERA.height : naturalHeight;
    const scale = Math.min((width * .95) / cameraWidth, (cameraViewportHeight * 1.32) / cameraHeight);
    const shell = document.querySelector?.(".shell");
    const seated = isSeated();
    headIsolation?.sync(seated);
    if (seatedComposition) {
      seatedComposition.back.visible = seated && isSeatedLayered();
      seatedComposition.body.visible = seated && isSeatedLayered();
    }
    if (seated) {
      // Align the seated sprite inside the exact same 941x1672 scene plane.
      // These values come from the image crop, not device-specific pixels.
      const sprite = seatedComposition?.body;
      if (sprite) {
        const layout = window.JadeSeatedScene?.layout ?? {top: .406699, height: .562201};
        sprite.position.set(width * .127524, height * layout.top);
        sprite.width = width * .712009;
        sprite.height = height * layout.height;
      }
    }
    if (seated || standingPortrait) {
      const headScale = 1.30;
      placeModel(Math.max(.05, scale * headScale), width * .555, cameraViewportHeight * .584,
        naturalWidth, naturalHeight);
      return;
    }
    const immersive = shell?.classList.contains("is-room-only");
    const miniScene = shell?.dataset?.view && shell.dataset.view !== "home" && !immersive;
    if (miniScene) {
      // Short menu scenes give the head the top edge. Scale the whole model,
      // keeping its proportions while allowing the lower body to be cropped.
      const miniScale = Math.max(.05, Math.min((width * .95) / cameraWidth, (height * 1.6) / cameraHeight));
      placeModel(miniScale, width * .5, Math.max(8, height * .04) + cameraHeight * miniScale * .5,
        naturalWidth, naturalHeight);
      return;
    }
    placeModel(Math.max(.05, scale * (immersive ? 1.9 : 1.5)),
      width * (immersive ? .55 : .58), height * (immersive ? .82 : .79),
      naturalWidth, naturalHeight);
  }

  function publishState(nextStatus, message = "") {
    rendererState = Object.freeze({status:nextStatus, modelId:activeProfile?.id || null,
      requestedId:desiredProfile?.id || "classic", message});
    if (typeof Event === "function") room?.dispatchEvent?.(new Event("jade-avatar-state"));
    publishBody(nextStatus === "ready" && !r21Reply ? "idle" : bodyState.phase, pendingIntent);
  }

  function profileFor(id) {
    return window.JadeModelCatalog ? window.JadeModelCatalog.get(id)
      : id === "classic" ? DEFAULT_PROFILE : null;
  }

  function setPresentation(profile) {
    if (room) room.dataset.avatarPresentation = profile.presentation;
  }

  function blockAfterCleanupFailure() {
    cleanupBlocked = true;
    status.textContent = "L’affichage doit être relancé. Recharge le salon pour réessayer.";
    fallback.classList.remove("hidden");
    publishState("error", status.textContent);
  }

  function releaseCurrentModel() {
    const errors = [];
    const attempt = fn => { try { fn(); } catch (error) { errors.push(error); } };
    if (!window.JadeARLite?.active) {
      attempt(returnToIdle);
      mouth = 0;
      speaking = false;
    } else {
      attempt(releaseAccent);
    }
    localAvailable = false;
    attempt(releaseLocalPage);
    attempt(() => releaseMotionBindings?.());
    releaseMotionBindings = null;
    r21Axes = [];
    r21Hair = null;
    r21Outfit = null;
    // Hide the old DOM body before any asynchronous replacement begins.
    attempt(() => window.JadeSeatedScene?.deactivate?.());
    if (room) {
      room.dataset.seatedReady = "false";
      room.dataset.seatedCompositor = "false";
      delete room.dataset.avatarModel;
    }
    attempt(stopRendering);
    cancelPendingVisibilityPause();
    if (seatedComposition) {
      const composition = seatedComposition;
      seatedComposition = null;
      attempt(() => composition.restore?.());
      attempt(() => composition.back.parent?.removeChild(composition.back));
      attempt(() => composition.body.parent?.removeChild(composition.body));
      attempt(() => composition.back.destroy?.({children:true}));
      attempt(() => composition.body.destroy?.({texture:true, baseTexture:true}));
    }
    if (modelLease) attempt(() => modelLease.dispose());
    if (shakeLayer) {
      attempt(() => shakeLayer.destroy());
      shakeLayer = null;
    }
    modelLease = null;
    model = null;
    activeProfile = null;
    standingCamera = null;
    framing = {x:0, y:0, zoom:1};
    savedFraming = null;
    fittingSlot = "";
    headIsolation = null;
    renderRunning = false;
    hasStartedRendering = false;
    resumeFromPause = false;
    if (errors.length) {
      const error = new Error("Previous model could not be released");
      error.cleanupFailed = true;
      throw error;
    }
  }

  function ensureRenderer() {
    if (pixi) return;
    const PIXI = window.PIXI;
    if (!PIXI?.Application || !window.Live2DCubismCore || !window.JadeAvatarModelLoader)
      throw new Error("Live2D renderer unavailable");
    pixi = new PIXI.Application({resizeTo:target, autoDensity:true,
      resolution:Math.min(window.devicePixelRatio || 1, lightGraphics ? 1.5 : 2),
      antialias:!lightGraphics, backgroundAlpha:0, transparent:true});
    target.appendChild(pixi.view);
    pixi.ticker.stop();
    // Update the transient transform before Pixi derives world transforms for drawing.
    pixi.ticker.add(updateShakeLayer, undefined, PIXI.UPDATE_PRIORITY?.NORMAL ?? 0);
    // One canvas, observer and ticker for the whole session, never one per choice.
    pixi.ticker.add(() => {
      adjustRenderRate();
      try {
        // DOM fallback still needs to hide the model's original standing body.
        headIsolation?.sync(isSeated());
        const core = model?.internalModel?.coreModel;
        if (activeProfile?.id !== "next" && typeof core?.setParameterValueById === "function")
          core.setParameterValueById("ParamMouthOpenY", mouth);
      } catch (_) {}
    }, undefined, PIXI.UPDATE_PRIORITY?.LOW ?? -50);
    observer = new ResizeObserver(resize);
    observer.observe(target);
  }

  function mountModel(lease, profile) {
    const next = lease.model;
    const cubism = next.internalModel.coreModel;
    if (!cubism.getDrawableRenderOrders()) {
      const core = cubism.getModel();
      if (core.getRenderOrders?.()?.length !== cubism.getDrawableCount())
        throw new Error("Cubism render order is incompatible with this model");
      cubism.getDrawableRenderOrders = () => core.getRenderOrders();
    }
    modelLease = lease;
    model = next;
    activeProfile = profile;
    setPresentation(profile);
    if (room) room.dataset.avatarModel = profile.id;
    headIsolation = profile.presentation === "seated"
      ? window.JadeHeadIsolation?.forModel?.(cubism) ?? null : null;
    model.anchor.set(.5, .5);
    if (profile.id === "next") {
      shakeLayer = new window.PIXI.Container();
      shakeLayer.addChild(model);
      pixi.stage.addChild(shakeLayer);
    } else {
      pixi.stage.addChild(model);
    }
    resize();
    fallback.classList.add("hidden");
    if (typeof Event === "function") room?.dispatchEvent?.(new Event("jade-avatar-ready"));
    if (profile.id === "next") releaseMotionBindings = bindR21MotionPlayback(next, profile.idleMotion);
    if (profile.idleMotion) playMotion(profile.idleMotion, 0,
      profile.id === "next" ? window.PIXI?.live2d?.MotionPriority?.IDLE ?? 1 : undefined);
    syncRenderVisibility();
    if (profile.id === "next") void warmReplyMotions(next);
  }

  async function switchTo(profile, version, recovering = false) {
    if (cleanupBlocked || version !== selectionVersion) return false;
    if (model && activeProfile?.id === profile.id) {
      publishState("ready");
      return true;
    }
    let lease = null;
    try {
      ensureRenderer();
      releaseCurrentModel();
      setPresentation(profile);
      fallback.classList.remove("hidden");
      status.textContent = "Chargement de Jade…";
      publishState("loading", recovering
        ? "Retour au modèle classique…" : "Chargement du modèle…");
      lease = await window.JadeAvatarModelLoader.load(profile);
      if (version !== selectionVersion) {
        lease.dispose();
        return false;
      }
      mountModel(lease, profile);
      publishState("ready", recovering
        ? "Jade r21 n’a pas pu être chargée. Le modèle classique est rétabli." : "");
      return true;
    } catch (error) {
      console.warn("Jade Live2D:", error);
      try {
        if (modelLease === lease && lease) releaseCurrentModel();
        else if (lease) lease.dispose();
      } catch (cleanupError) { error = cleanupError; }
      if (error?.cleanupFailed) {
        blockAfterCleanupFailure();
        return false;
      }
      if (version !== selectionVersion) return false;
      const alternative = profileFor("classic");
      if (profile.id !== "classic" && !recovering && alternative?.available && alternative.manifestUrl) {
        await switchTo(alternative, version, true);
        return false;
      }
      status.textContent = "Impossible de charger Jade. Recharge le salon pour réessayer.";
      fallback.classList.remove("hidden");
      publishState("error", status.textContent);
      return false;
    }
  }

  function selectModel(id) {
    if (cleanupBlocked) return Promise.resolve(false);
    const profile = profileFor(id);
    if (!profile?.available || !profile.manifestUrl) {
      publishState(rendererState.status === "idle" ? "error" : rendererState.status,
        "Ce modèle n’est pas encore disponible.");
      return Promise.resolve(false);
    }
    if (pendingSelection?.id === id) return pendingSelection.promise;
    desiredProfile = profile;
    const version = ++selectionVersion;
    // A later request never starts while an older SDK setup is unsettled.
    // Obsolete loads are disposed without mounting before this queue advances.
    const promise = selectionQueue.then(() => switchTo(profile, version)).finally(() => {
      if (pendingSelection?.version === version) pendingSelection = null;
    });
    selectionQueue = promise.catch(() => {});
    pendingSelection = {id, version, promise};
    return promise;
  }

  async function start() {
    try {
      const response = await fetch("/assets/intent-visuals.json", {
        mode:"same-origin", credentials:"omit", cache:"no-store"
      });
      if (response.ok) {
        const data = await response.json();
        if (data.version === 1 && data.intents && typeof data.enabled === "boolean") {
          palette = data;
          publishBody();
        }
      }
    } catch (_) { /* Optional palette never prevents loading the default model. */ }
    await window.JadeModelCatalog?.ready;
    if (!desiredProfile) await selectModel(window.JadeModelCatalog?.defaultId || "classic");
  }
  void start();
})();
