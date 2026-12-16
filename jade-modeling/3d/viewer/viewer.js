import { MathUtils, PerspectiveCamera, Vector3 } from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { drawingCamera } from "./study-turn.js";
import { createARView } from "./ar-lite-renderer.js";

const $ = selector => document.querySelector(selector);
const presets = {
  // Target (height, depth), distance, portrait height and minimum width.
  head:  [1.019, -.027, 3.4, .6105, .46],
  body:  [.65, 0, 2.4, 1.44, .64],
  close: [1.095, .023, .84, .345, .323],
  bust:  [.907, 0, 1.25, .495, .51],
  skirt: [.636, 0, 1.16, .472, .55],
  foot:  [.09, .016, .8, .238, .328],
};
const labels = {
  Neutral: "Attention", Playful: "Malice", Excited: "Enthousiasme", Curious: "Curiosité",
  Tender: "Tendresse", Reassuring: "Réconfort", Serious: "Concentration",
  Sad: "Tristesse", Angry: "Indignation", Surprised: "Surprise",
};
const anchor = Object.freeze({x: 0, z: 0, yaw: 0});
const embedded = $("#asset");
const canvas = $("canvas");
const status = $("#status");

async function load(view) {
  if (!embedded) return view.load({url: "../model/jade.glb"});
  // In the portable file all dependencies, including the editable model's
  // exported animations, are embedded. No local server or camera is used.
  const text = embedded.textContent.trim();
  const data = Uint8Array.fromBase64 ? Uint8Array.fromBase64(text) : Uint8Array.from(atob(text), c => c.charCodeAt(0));
  embedded.remove();
  return view.load({embedded: data.buffer});
}

async function start() {
  const view = createARView(canvas, {studio: true, onContextLost() {
    status.textContent = "Rendu interrompu. Rouvre la page pour relancer la 3D.";
  }});
  const clips = new Map((await load(view)).map(c => [c.name, c]));
  const frame = $("#frame"), clip = $("#clip"), speech = $("#speech");
  const tour = $("#tour"), pause = $("#pause"), compare = $("#compare");
  const camera = new PerspectiveCamera(20, 1, .06, 30);
  const orbit = new OrbitControls(camera, canvas);
  orbit.enablePan = false;
  orbit.minPolarAngle = Math.PI * .095;
  orbit.maxPolarAngle = Math.PI * .865;
  orbit.zoomSpeed = .9;
  const direction = new Vector3();
  const angles = Array.from(document.querySelectorAll("button[data-angle]"));
  for (const [name] of clips) {
    if (name === "Idle") continue;
    const [intent, variation] = name.split("_");
    clip.add(new Option((labels[intent] || intent) + " · " + variation, name));
  }
  let now = 0, previous = null, sequence = 0, startedAt = 0;
  let paused = false, rotating = false, paired = false, animationFrame;
  let pose, basis, optics, width, height;
  let drawing = null, studying = false;
  const drawings = Array.from(document.querySelectorAll('button[data-drawing]'));

  function draw() {
    // All placement, animated geometry, strokes and contact shadow go
    // through the production renderer. Only the orbit camera is synthetic.
    view.render({anchor, basis, pose, optics, width, height, time: now, studyYaw: drawing?.studyYaw});
  }

  function placeCamera() {
    camera.updateMatrixWorld(true);
    const column = i => direction.setFromMatrixColumn(camera.matrixWorld, i).toArray();
    basis = {right: column(0), up: column(1), back: column(2)};
    pose = {x: camera.position.x, height: camera.position.y, z: camera.position.z};
    const yaw = MathUtils.radToDeg(orbit.getAzimuthalAngle());
    for (const button of angles) {
      const delta = Math.abs(yaw - Number(button.dataset.angle));
      button.setAttribute("aria-pressed", String(Math.min(delta, 360-delta) < .6));
    }
    draw();
  }

  function reframe(yaw = orbit.getAzimuthalAngle(), pitch = 0) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    // Thin painted lashes need subpixel samples on ordinary desktop
    // displays too. The studio renderer caps the longer edge at 1920.
    const dpi = 2;
    width = Math.round(dpi * rect.width);
    height = Math.round(dpi * rect.height);
    camera.aspect = width/height;
    let [y, z, distance, h, w] = presets[frame.value];
    let x = 0;
    if (paired && drawing) {
      // The other drawing consists of two 768 × 1024 portraits. Offset
      // the camera target a little to keep both ear tips in view.
      [x, y, z] = drawing.target;
      distance = drawing.radius;
      h = drawing.height;
      w = h * .75;
    } else if (paired) {
      // The master is the 1181 × 1253 upper crop of the 3:4 proof camera.
      w = h * 3/4;
      y += (h - w * 1253/1181) / 2;
      h = w * 1253/1181;
    }
    const ty = Math.max(h, w/camera.aspect) / (2*distance);
    optics = {tx: ty * camera.aspect, ty};
    camera.fov = MathUtils.radToDeg(2*Math.atan(ty));
    camera.updateProjectionMatrix();
    orbit.target.set(x, y, z);
    orbit.minDistance = Math.max(.31, distance*.22);
    orbit.maxDistance = distance*2.35;
    const horizontal = distance*Math.cos(pitch);
    camera.position.copy(orbit.target).add(direction.set(
      Math.sin(yaw)*horizontal, Math.sin(pitch)*distance, Math.cos(yaw)*horizontal));
    orbit.update();
    placeCamera();
  }

  function setTour(enabled) {
    rotating = enabled;
    tour.setAttribute("aria-pressed", String(enabled));
    tour.querySelector("span").textContent = enabled ? "Arrêter le tour" : "Tour à 360°";
  }

  function setDrawing(name) {
    drawing = name === "front" ? null : drawingCamera(name);
    $("#field").classList.toggle("turned", Boolean(drawing));
    $("#front").hidden = Boolean(drawing);
    $("#sheet").hidden = !drawing;
    $("#sheet").classList.toggle("right", name === "right");
    for (const button of drawings) {
      button.setAttribute("aria-pressed", String(button.dataset.drawing === name));
    }
  }

  function poseDrawing(name) {
    setDrawing(name);
    setTour(false);
    // Move to the following exhalation so a previous gesture or blink
    // can't contaminate the painted reference pose when it is paused.
    const cycle = 36000;
    now = (Math.floor(now/cycle) + 1) * cycle;
    startedAt = now;
    sequence++;
    paused = true;
    studying = true;
    clip.value = "Idle";
    speech.checked = false;
    applyPose();
    reframeStudy();
    schedule();
  }

  function reframeStudy() {
    reframe(MathUtils.degToRad(drawing?.yaw ?? 0), MathUtils.degToRad(drawing?.pitch ?? 0));
  }

  function setPaired(enabled) {
    paired = enabled;
    $("#drawings").hidden = !enabled;
    setDrawing("front");
    if (studying) {
      studying = false;
      applyPose();
    }
    $("#field").classList.toggle("paired", enabled);
    frame.value = "head";
    $("#reference").hidden = !enabled;
    $("#model figcaption").hidden = !enabled;
    compare.setAttribute("aria-pressed", String(enabled));
    setTour(false);
    reframe(0);
  }

  function applyPose() {
    if (studying) {
      const opening = drawing?.mouthOpen ?? 0;
      view.setAvatarState({clip: "Idle", phase: "idle", sequence, phaseChangedAt: now - 500,
        speaking: opening > 0, mouthOpen: opening, mouthForm: drawing?.mouthForm});
      return;
    }
    const age = now - startedAt;
    const motion = clips.get(clip.value);
    const idle = motion.name === "Idle";
    const voice = speech.checked && (idle || age < 4200);
    const s = age/1000;
    const opening = voice ? (.15 + .63 * Math.sin(s * 2.3)**2) * Math.sin(s * 9.2)**2 : 0;
    view.setAvatarState({
      clip: motion.name, sequence, startedAt, heldFace: motion.heldFace,
      phase: idle ? "idle" : age < 4200 ? "playing" : "return",
      phaseChangedAt: idle ? startedAt : startedAt + 4200,
      speaking: voice, mouthOpen: opening,
    });
  }

  function tick(time) {
    const elapsed = previous === null ? 0 : Math.max(0, Math.min(100, time-previous));
    previous = time;
    if (!paused) {
      now += elapsed;
      applyPose();
    }
    if (rotating) {
      const angle = orbit.getAzimuthalAngle() + elapsed * Math.PI/9000;
      const radius = Math.hypot(camera.position.x - orbit.target.x, camera.position.z - orbit.target.z);
      camera.position.x = orbit.target.x + radius*Math.sin(angle);
      camera.position.z = orbit.target.z + radius*Math.cos(angle);
      orbit.update();
    } else if (!paused) draw();
    if (!paused || rotating) animationFrame = requestAnimationFrame(tick);
  }

  function schedule() {
    cancelAnimationFrame(animationFrame);
    previous = null;
    pause.setAttribute("aria-pressed", String(paused));
    pause.querySelector("span").textContent = paused ? "Reprendre" : "Pause";
    $("#symbol").setAttribute("d", paused ? "M7 4v16l12-8Z" : "M8 5v14m8-14v14");
    animationFrame = requestAnimationFrame(tick);
  }

  function play() {
    studying = false;
    sequence++;
    startedAt = now;
    paused = false;
    applyPose();
    placeCamera();
    schedule();
  }

  orbit.addEventListener("change", placeCamera);
  orbit.addEventListener("start", () => setTour(false));
  for (const button of angles) button.addEventListener("click", () => {
    setTour(false);
    reframe(MathUtils.degToRad(Number(button.dataset.angle)));
  });
  const resize = new ResizeObserver(() => studying && !rotating ? reframeStudy() : reframe());
  for (const button of drawings) button.addEventListener("click", () => poseDrawing(button.dataset.drawing));
  resize.observe(canvas);
  compare.addEventListener("click", () => setPaired(!paired));
  frame.addEventListener("change", () => {
    const selection = frame.value;
    if (paired) setPaired(false);
    frame.value = selection;
    reframe();
  });
  tour.addEventListener("click", () => { setTour(!rotating); schedule(); });
  clip.addEventListener("change", play);
  $("#play").addEventListener("click", play);
  pause.addEventListener("click", () => {
    studying = false;
    paused = !paused;
    schedule();
  });
  speech.addEventListener("change", play);
  $("#save").addEventListener("click", () => {
    placeCamera();
    const link = document.createElement("a");
    link.download = "Jade-" + frame.value + "-" + clip.value + ".png";
    link.href = canvas.toDataURL("image/png");
    link.click();
  });

  window.addEventListener("pagehide", event => {
    if (event.persisted) return;
    cancelAnimationFrame(animationFrame);
    resize.disconnect();
    orbit.dispose();
    view.dispose();
  });
  for (const control of document.querySelectorAll("button,select,input")) control.disabled = false;
  status.textContent = "";
  reframe(0);
  play();
}

start().catch(error => {
  status.textContent = "Ouverture impossible. " + error.message;
});
