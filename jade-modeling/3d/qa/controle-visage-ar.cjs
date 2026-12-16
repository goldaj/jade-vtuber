// One still per camera, using the renderer and texture budget shipped to the phone.
const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");
const { chromium } = require("playwright-core");

const faceCameras = [
  { name: "face", yaw: 0, pitch: 0 },
  { name: "plongee", yaw: 0, pitch: 30 },
  { name: "gauche", yaw: -40, pitch: 30 },
  { name: "droite", yaw: 40, pitch: 30 },
  { name: "profil-gauche", yaw: -90, pitch: 0 },
  { name: "profil-droit", yaw: 90, pitch: 0 },
  { name: "dessous", yaw: 25, pitch: -20, verticalFov: 42, aimBelowMetres: .025 },
  { name: "dos", yaw: 180, pitch: 0 },
  { name: "detail-frontal", yaw: 0, pitch: 0, verticalFov: 38, aimBelowMetres: .025 },
  { name: "detail-plongee", yaw: 0, pitch: 12, verticalFov: 38, aimBelowMetres: .025 },
  { name: "detail-gauche", yaw: -40, pitch: 12, verticalFov: 38, aimBelowMetres: .025 },
  { name: "detail-droite", yaw: 40, pitch: 12, verticalFov: 38, aimBelowMetres: .025 },
  { name: "surprise", yaw: 40, pitch: 12, verticalFov: 38, aimBelowMetres: .025,
    clip: "Surprised_A", timeMs: 300, mouthOpen: .75 },
];

const eyeViews = [
  { name: "face", yaw: 0, pitch: 0 },
  { name: "plongee", yaw: 0, pitch: 12 },
  { name: "plongee-haute", yaw: 0, pitch: 30 },
  { name: "detail-gauche", yaw: -40, pitch: 12 },
  { name: "detail-droite", yaw: 40, pitch: 12 },
  { name: "portrait-gauche", yaw: 35, pitch: 0, verticalFov: 70, aimBelowMetres: 0 },
  { name: "portrait-droit", yaw: -35, pitch: 0, verticalFov: 70, aimBelowMetres: 0 },
  ...[-120, -90, -60, -35, 35, 60, 90, 120].map(yaw => ({
    name: "orbite" + yaw, yaw, pitch: 0,
  })),
  { name: "clin", yaw: 0, pitch: 0, clip: "Playful_A", timeMs: 400 },
  { name: "clin-profil-gauche", yaw: -90, pitch: 0, clip: "Playful_A", timeMs: 400 },
  { name: "clin-profil-droit", yaw: 90, pitch: 0, clip: "Playful_A", timeMs: 400 },
  { name: "triste", yaw: 0, pitch: 0, clip: "Sad_A", timeMs: 667 },
].map(camera => ({ verticalFov: 38, aimBelowMetres: .025, ...camera }));

// Keep the lens, distance and camera angles from the eye review for direct comparison.
const contourViews = [
  ...eyeViews.filter(camera => ["face", "detail-gauche", "detail-droite",
    "orbite-90", "orbite90"].includes(camera.name)),
  ...[-55, -35, 35, 55].map(yaw => ({ name: "joue" + yaw,
    yaw, pitch: 12, verticalFov: 38, aimBelowMetres: .025 })),
  ...[-40, 40].map(yaw => ({ name: yaw < 0 ? "ensemble-gauche" : "ensemble-droite",
    yaw, pitch: 12, verticalFov: 80, aimBelowMetres: 0 })),
  ...[-40, 40].map(yaw => ({ name: yaw < 0 ? "parole-gauche" : "parole-droite",
    yaw, pitch: 12, verticalFov: 38, aimBelowMetres: .025,
    clip: "Surprised_A", timeMs: 300, mouthOpen: .75 })),
  ...[-90, 90].map(yaw => ({ name: yaw < 0 ? "parole-profil-gauche" : "parole-profil-droit",
    yaw, pitch: 0, verticalFov: 38, aimBelowMetres: .025,
    clip: "Surprised_A", timeMs: 300, mouthOpen: .75 })),
];

// Level, longer-distance portraits let the review select a view whose visible
// far/near iris widths approach the drawing. The drawing has no camera metadata.
const drawingAngles = [-35, -30, -25, -20, 20, 25, 30, 35];
const drawingPortraits = drawingAngles.map(yaw => ({ name: "dessin" + yaw,
  yaw, pitch: 0, radius: .85, verticalFov: 17.5, aimBelowMetres: .025 }));
const drawingViews = [
  ...drawingPortraits,
  ...drawingPortraits.map(camera => ({ ...camera, name: "parole-" + camera.name,
    clip: "Surprised_A", timeMs: 300, mouthOpen: .75 })),
];

const bangMotion = Array.from({ length: 31 }, (_, i) => ({
  name: "frange-" + String(i).padStart(2, "0"), yaw: 40, pitch: 12, verticalFov: 38,
  aimBelowMetres: .025, clip: "Serious_A", sequence: 1, timeMs: i * 50,
  // A controlled spoken opening through the salon input, identical in both recordings.
  mouthOpen: .55 * Math.sin(Math.PI * i / 30) ** 2,
}));
const bangViews = [
  ...eyeViews.filter(camera => ["face", "detail-gauche", "detail-droite",
    "orbite-90", "orbite90"].includes(camera.name)),
  ...[-40, 0, 40].map(yaw => ({ name: "coiffure" + yaw,
    yaw, pitch: 0, radius: .70, verticalFov: 50, aimBelowMetres: 0 })),
  { name: "dessous-frange", yaw: 25, pitch: -18, verticalFov: 42, aimBelowMetres: .025 },
  ...bangMotion,
];
// An independent session starts at zero for the head-turn comparison as well.
const bangTurn = bangMotion.slice(0, 25).map((camera, i) => ({
  ...camera, name: "rotation-" + String(i).padStart(2, "0"), clip: "Playful_A",
  mouthOpen: .55 * Math.sin(Math.PI * i / 24) ** 2,
}));

// Compare the garment at rest and on the first inhale. Use the same lens
// at both ends, including the side where the arm hides part of the cloth.
const torso = { target: [0, .906, .012], radius: .68, verticalFov: 36, pitch: 0 };
const breathViews = [0, 2250, 4770, 12300].flatMap(timeMs => [
  ...[-90, -40, 0, 40, 65, 90, 140, 180].map(yaw => ({
    ...torso, name: "buste" + yaw + "-" + timeMs, yaw, timeMs,
  })),
  { ...torso, name: "plongee-" + timeMs, yaw: 24, pitch: 32, timeMs },
  { ...torso, name: "manche-" + timeMs, yaw: -64, pitch: -18, timeMs },
  { ...torso, name: "taille-" + timeMs, target: [0, .68, 0], radius: .88, yaw: 138, timeMs },
  { name: "pied-" + timeMs, target: [0, .65, 0], radius: 1.77, verticalFov: 46, yaw: 0, pitch: 0, timeMs },
]);

const breathMotion = Array.from({ length: 246 }, (_, frame) => ({
  name: "souffle-" + String(frame).padStart(3, "0"), timeMs: frame * 40,
  target: frame < 120 ? [0, .971, 0] : torso.target, radius: .9,
  verticalFov: frame < 120 ? 44 : 26, yaw: frame < 120 ? 30 : 72, pitch: frame < 120 ? 6 : 0,
}));

// A continuous 36 s performance, with fixed camera cuts near the seven
// troughs of the source curve. Start and finish on the same full figure.
const feet = { target: [0, .65, 0], radius: 1.77, verticalFov: 46, yaw: 0, pitch: 0 };
const portrait = { target: [0, .966, 0], radius: .96, verticalFov: 42, pitch: 0 };
const cuts = [
  [4.77, feet],
  [9.82, { ...portrait, yaw: 30, pitch: 6 }],
  [15.08, { ...portrait, yaw: 85 }],
  [20.54, { ...torso, target: [0, .892, 0], yaw: 58, verticalFov: 31 }],
  [25.24, { target: [0, .88, 0], radius: 1.32, verticalFov: 40, yaw: 145, pitch: 2 }],
  [30.89, { ...portrait, yaw: -52, pitch: 17, verticalFov: 45 }],
  [36, feet],
];
const breathCycle = Array.from({ length: 36 * 30 }, (_, frame) => ({
  ...cuts.find(([end]) => frame / 30 < end)[1],
  name: "cycle-" + String(frame).padStart(4, "0"), timeMs: 1000 * frame / 30,
}));

// A long lens for matching the silhouettes on the approved drawings, and
// close views with the same perspective as the original phone review.
const plate = { target: [0, 1.019, -.027], radius: 3.4, verticalFov: 10.26, pitch: 0 };
// The same instant from three stationary cameras. The central column
// includes both feet to expose any unwanted translation of the anchor.
const stillCameras = [
  ["face", {...plate, yaw:-12}],
  ["pied", feet],
  ["profil", {target:[0,1.016,-.026], radius:1.04, verticalFov:33.4, pitch:0, yaw:74}],
];
const idleStudy = Array.from({length:36*30}, (_, i) => stillCameras.map(([key, camera]) => ({
  ...camera, name:key+"-"+String(i).padStart(4,"0"), timeMs:1000*i/30,
}))).flat();

const artViews = [
  ...[-150, -120, -90, -60, -40, -30, -20, 0, 20, 30, 40, 60, 90, 120, 150, 180]
    .map(yaw => ({ ...plate, name: "portrait" + yaw, yaw })),
  ...[0, 35, 90, 135, 180].map(yaw => ({ ...feet, name: "pied" + yaw, yaw })),
  ...[-40, 0, 40, 90, 135, 180].flatMap(yaw => [25, -16].map(pitch => ({
    name: (pitch > 0 ? "haut" : "bas") + yaw, yaw, pitch,
    target: [0, 1.094, -.029], radius: .55, verticalFov: 58,
  }))),
  ...faceCameras.filter(c => !c.clip && ["detail-gauche", "detail-droite", "plongee"].includes(c.name)),
];

// Match the vertical extent of the 5064 drawing units used by the full
// r21 control render. At 15 m, foreshortening at the shoes stays below 1%.
const fullStudy = [0,20,45,75,90,120,150,180,-20,-45,-75,-90,-120,-150].map(yaw => ({
  ...feet, name:"r21-" + yaw, yaw, radius:15,
  verticalFov: Math.atan(1.30 * 5064 / (4641.85 * 30)) * 360/Math.PI,
}));

// A slow two-pixel dolly at a frozen instant. The four lenses and all
// positions are identical between the phone-size and double-size runs.
// These captures isolate texture shimmer from normal breathing.
const subpixel = [
  ["front", plate, 0], ["turn", plate, 38], ["dress", feet, 0], ["side",feet,72],
].flatMap(([name, lens, yaw])=>Array.from({length:17}, (_,i)=>{
  const move = i/8 * 2*lens.radius*Math.tan(lens.verticalFov*Math.PI/360)/960;
  const angle = yaw * Math.PI/180;
  const [x,y,z] = lens.target;
  return { ...lens, name: name+"-"+i, yaw, target: [x+move*Math.cos(angle), y, z-move*Math.sin(angle)] };
}));

// Continuous motion at the real salon clock. Only the camera orbits Jade.
// The 36-second breath keeps running across cuts and actions.
const artOrbit = Array.from({length: 360}, (_, i) => {
  const phase = i / 360;
  return { name: "tour-" + String(i).padStart(3, "0"), timeMs: 1000*i/30,
    yaw: phase * 360, pitch: 6 * Math.sin(phase*Math.PI*4),
    target: [0, 1.035, -.032], radius: 1.2, verticalFov: 27.5 };
});
const fullOrbit = artOrbit.map(v => ({
  ...v, ...feet, name: "silhouette-" + v.name.slice(-3),
  yaw: v.yaw, pitch: 0, radius: 2.4, verticalFov: 33.4,
}));

const faces = [
  "Curious", "Neutral", "Playful", "Excited", "Tender", "Reassuring",
  "Serious", "Sad", "Angry", "Surprised",
].flatMap(stem => ["A","B"].map(variation => stem + "_" + variation));
const artGestures = [
  ...[0, 3424, 3467, 3540, 3660].map(timeMs => ({
    ...plate, name: "repos-" + timeMs, timeMs, yaw: 0,
  })),
  ...faces.flatMap((clip, i) => {
    const startedAt = 4200 + 2400*i;
    const age = clip === "Playful_A" ? 400 : 540;
    return [
      { ...plate, name: clip + "-debut", yaw: 0, timeMs: startedAt },
      ...[0,30,-60,90].map(yaw => ({ ...plate, name: clip + "-" + yaw, clip, sequence: i + 1,
        timeMs: startedAt + age, startedAt, yaw, mouthOpen: .47 })),
    ];
  }),
];

// The same expressions without a voice override, including the native
// closed smile and surprise. Start at time zero to keep the breathing
// phase identical between separate acceptance runs.
const artActing = [
  { ...plate, name: "silence", timeMs: 0, yaw: 0 },
  ...faces.flatMap((clip, i) => {
    const startedAt = 4200 + 2400*i;
    const age = clip === "Playful_A" ? 400 : 540;
    return [
      { ...plate, name: clip + "-debut", yaw: 0, timeMs: startedAt },
      ...[0,30,-30].map(yaw => ({ ...plate, name: clip + "-" + yaw, clip, sequence: i + 1,
        timeMs: startedAt + age, startedAt, yaw, speaking: false })),
    ];
  }),
];

// Sample the same part of Idle for each held expression. Replaying a full
// 36 s cycle between clips prevents the automatic blink masking one sample.
const heldViews = [
  { ...plate, name: "silence", timeMs: 0, yaw: 0 },
  ...faces.flatMap((clip, i) => {
    const startedAt = 36000*i;
    return [
      { ...plate, name: clip + "-debut", yaw: 0, timeMs: startedAt },
      ...[0,30,-60].map(yaw => ({ ...plate, name: clip + "-" + yaw, clip, sequence: i + 1,
        timeMs: startedAt + 2370, startedAt, yaw, speaking: false, withHold: true })),
      { ...plate, name: clip + "-voix", clip, sequence: i + 1, timeMs: startedAt + 2580,
        startedAt, yaw: 0, speaking: true, withHold: true, mouthOpen: .39 },
      { ...plate, name: clip + "-contact", clip, sequence: i + 1, timeMs: startedAt + 3467,
        startedAt, yaw: 0, speaking: true, withHold: true, mouthOpen: 0 },
    ];
  }),
];

const blinkViews = Array.from({length: 26}, (_, i) => [0,45,-80].map(yaw => ({
  ...plate, name: "oeil-" + String(i).padStart(2, "0") + "-" + yaw, yaw,
  timeMs: 3375 + i*11, target: [0,1.095,-.027], verticalFov: 6.4,
}))).flat();
blinkViews.unshift({ ...plate, name: "silence", timeMs: 0, yaw: 0 });

// Isolate contact and reopening at the same instant, for the neutral,
// positive and negative forms. Neither the camera nor idle advances a
// frame within each row. This is a geometric control, not sample speech.
const testApertures = [0,.015,.03,.045,.055,.07,.09,.12,.15,.25,.5,.75,1];
const mouthStudies = [-1,0,1].flatMap(mouthForm => [0,45,75,-70,90].flatMap(yaw =>
  testApertures.map(mouthOpen => ({
    name: "levre-" + mouthForm + "-" + yaw + "-" + Math.round(1000 * mouthOpen),
    voiceOnly: true, mouthForm, mouthOpen, timeMs: 0, yaw, pitch: 0,
    target: [0,1.065,.044], radius: .30, verticalFov: 25,
  }))
));

const phoneDetails = [-75,-42,0,42,75,90,110,125].flatMap(yaw => [0,15].map(pitch => ({
  name: "mobile-" + yaw + "-" + pitch, yaw, pitch, radius: .4, target: [0,1.125,.02],
  verticalFov: 38, timeMs: 1200, voiceOnly: true, mouthOpen: .25, mouthForm: .1,
})));

// Inspect the illustrated returns that the frontal drawing cannot show.
const details = [
  ...[-1,1].flatMap(side => [-15,10,35,55,80,105,135,170].map(angle => ({
    name: "manche-" + (side < 0 ? "R" : "L") + "-" + angle, yaw: side * angle, pitch: 0,
    target: [.105*side, .924, -.025], radius: .60, verticalFov: 24,
  }))),
  ...[0,40,90,140,180].flatMap(yaw => [
    { name:"taille-" + yaw, yaw, pitch: 0, target:[0,.632,0], radius:.78, verticalFov:36 },
    { name:"main-" + yaw, yaw, pitch: 5, target:[.164,.588,.05], radius:.5, verticalFov:26 },
    { name:"souliers-" + yaw, yaw, pitch:12, target:[0,.068,.015], radius:.6, verticalFov:31 },
  ]),
];

const performanceCuts = [
  [0, null], [1350, "Playful_A"], [3410, "Curious_A"], [5820, "Surprised_A"],
  [8390, "Tender_B"], [10950, null],
];
const expressionReel = Array.from({ length: 360 }, (_, frame) => {
  const t = frame * 1000/30;
  const sequence = performanceCuts.findLastIndex(([start]) => t >= start);
  const [startedAt, clip] = performanceCuts[sequence];
  const age = (t-startedAt)/1000;
  const aperture = .55 * Math.sin(2.7*Math.PI*age)**2 * Math.sin(Math.PI * Math.min(1, age/1.49))**2;
  const returnAt = (performanceCuts[sequence+1]?.[0] ?? 12000) - 245;
  return { name: "jeu-" + String(frame).padStart(3,"0"), timeMs: t, clip, sequence, startedAt,
    phase: t >= returnAt ? "return" : "accent", phaseChangedAt: returnAt, withHold: Boolean(clip),
    speaking: t >= 3410 && clip !== null, mouthOpen: aperture,
    yaw: 26*Math.sin(t/12000*2*Math.PI), pitch: 4, target: [0,1.091,-.025],
    radius: .86, verticalFov: 31 };
});

async function main() {
  const [assetPath, outputPath, executablePath, suite = "visage", selectedNames] = process.argv.slice(2);
  const { drawingCamera } = await import("../viewer/study-turn.js");
  const studies = ["right","left"].map(side => ({
    ...drawingCamera(side), voiceOnly: side === "left",
  }));
  const suites = { visage: faceCameras, yeux: eyeViews, contour: contourViews, dessin: drawingViews,
    frange: bangViews, "frange-flexion": bangTurn, souffle: breathViews, "souffle-anime": breathMotion,
    "souffle-cycle": breathCycle, art: artViews, "art-atelier": artViews, "art-tour": artOrbit,
    "art-repos": idleStudy, "art-mobile": phoneDetails, "art-details": details, "art-bouche": mouthStudies, "art-jeu": artActing,
    "art-tenue": heldViews, "art-clignement": blinkViews, "art-silhouette": fullOrbit,
    "art-filtre": subpixel, "art-filtre-hd": subpixel,
    "art-dessins": studies, "art-gabarit": fullStudy, "art-gestes": artGestures, "art-parole": expressionReel };
  if (!assetPath || !outputPath || !executablePath || !Object.hasOwn(suites, suite)) {
    throw new Error("Usage: node controle-visage-ar.cjs <asset.glb> <output-dir> <chromium-exe> [" +
      Object.keys(suites).join("|") + "] [view1,view2]");
  }
  const selection = selectedNames && new Set(selectedNames.split(","));
  const cameras = selection ? suites[suite].filter(camera => selection.has(camera.name)) : suites[suite];
  if (selection && cameras.length !== selection.size) throw new Error("Vue absente de la suite " + suite);
  // Replay an old GLB with its own matching bundle without replacing the
  // live salon files. The manifest pins both files by content.
  const rendererPath = process.env.JADE_AR_QA_RENDERER ||
    path.resolve(__dirname, "../../../src/jade_runtime/mobile_web/ar-lite-renderer.js");
  const asset = fs.readFileSync(assetPath);
  if (cameras.some(camera => camera.withHold)) {
    const model = JSON.parse(asset.toString("utf8", 20, 20 + asset.readUInt32LE(12)));
    for (const camera of cameras.filter(camera => camera.withHold)) {
      camera.heldFace = model.animations.find(a => a.name === camera.clip)?.extras?.heldFace;
      if (!camera.heldFace) throw new Error("Pose tenue absente pour " + camera.clip);
    }
  }
  fs.mkdirSync(outputPath, { recursive: true });
  const studio = suite === "art-dessins" || suite === "art-atelier" || suite === "art-filtre-hd";
  const [width, height] = studio ? [1440,1920] : suite === "art-mobile" ? [432,960] :
    suite === "souffle-cycle" || suite.startsWith("art") ? [720, 960] : [480, 640];
  const framing = { target: [0, 1.15, .02], radius: .38, verticalFov: 70 };
  const angle = process.env.JADE_AR_QA_GPU === "d3d11" ? "d3d11" : "swiftshader";
  const browser = await chromium.launch({
    executablePath, headless: true,
    args: ["--use-gl=angle", "--use-angle=" + angle, "--enable-gpu",
      angle === "swiftshader" ? "--enable-unsafe-swiftshader" : "--disable-software-rasterizer",
      "--num-raster-threads=1", "--renderer-process-limit=1"],
  });
  try {
    const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("console", event => {
      if (event.type() === "error") errors.push(event.text());
    });
    const html = '<!doctype html><meta charset="utf-8"><style>*{margin:0}body{background:#e8e4de}canvas{display:block;width:100vw;height:100vh}</style><canvas></canvas>';
    await page.route("**/*", route => {
      const { hostname, pathname } = new URL(route.request().url());
      if (hostname !== "jade.test") return route.abort();
      if (pathname === "/") return route.fulfill({ contentType: "text/html", body: html });
      if (pathname === "/jade.glb") return route.fulfill({ contentType: "model/gltf-binary", body: asset });
      if (pathname === "/renderer.js") return route.fulfill({ contentType: "application/javascript", path: rendererPath });
      return route.abort();
    });
    await page.goto("http://jade.test/");
    await page.evaluate(async studio => {
      const { createARView } = await import("/renderer.js");
      window.view = createARView(document.querySelector("canvas"), {studio});
      await window.view.load({ url: "/jade.glb" });
      window.view.setAvatarState({ clip: "Idle", sequence: 0 });
    }, studio);
    for (const camera of cameras) {
      const visible = await page.evaluate(({ camera, width, height, framing }) => {
        const yaw = camera.yaw * Math.PI / 180, pitch = camera.pitch * Math.PI / 180;
        const sy = Math.sin(yaw), cy = Math.cos(yaw), sp = Math.sin(pitch), cp = Math.cos(pitch);
        const offset = [sy * cp, sp, cy * cp].map(value => value * (camera.radius ?? framing.radius));
        const [x, y, z] = (camera.target ?? framing.target).map((t, i) => t + offset[i]);
        // Keep the eye point fixed. Tilt only the close-up lens so the chin and neck fit.
        offset[1] += camera.aimBelowMetres ?? 0;
        const length = Math.hypot(...offset);
        const back = offset.map(value => value / length);
        const up = [-sy * back[1], Math.hypot(back[0], back[2]), -cy * back[1]];
        const ty = Math.tan((camera.verticalFov ?? framing.verticalFov) * Math.PI / 360);
        const frame = {
          basis: { back, right: [cy, 0, -sy], up },
          pose: { x, height: y, z }, optics: { tx: ty * width / height, ty },
          anchor: { x: 0, z: 0, yaw: 0 }, studyYaw: camera.studyYaw, time: camera.timeMs ?? 0, width, height,
        };
        // A selected fragment can start halfway through a blink. Start the
        // mixer at zero even when its first full-frame capture was filtered out.
        if (!window.jadeClockStarted) {
          if (frame.time) window.view.render({...frame,time:0});
          window.jadeClockStarted = true;
        }
        if (camera.voiceOnly) {
          window.view.setAvatarState({ clip: "Idle", phase: "idle", sequence: 0,
            speaking: true, mouthOpen: camera.mouthOpen, mouthForm: camera.mouthForm });
        }
        if (!camera.clip && window.previousClip) {
          window.view.setAvatarState({ phase: "idle", phaseChangedAt: camera.timeMs - 250, sequence: 0 });
          window.previousClip = null;
        }
        if (camera.clip) {
          if (window.previousClip && window.previousClip !== camera.clip) {
            // End the previous wink before sampling a different baked gesture.
            window.view.setAvatarState({ phase: "idle", phaseChangedAt: 0, sequence: 0 });
            window.view.render(frame);
          }
          window.view.setAvatarState({ clip: camera.clip, phase: camera.phase ?? "accent", sequence: camera.sequence ?? camera.timeMs,
            heldFace: camera.heldFace, phaseChangedAt: camera.phaseChangedAt,
            startedAt: camera.startedAt ?? 0, speaking: camera.speaking ?? true, mouthOpen: camera.mouthOpen });
          window.previousClip = camera.clip;
        }
        return window.view.render(frame);
      }, { camera, width, height, framing });
      if (!visible) throw new Error("GLB absent du cadre " + camera.name);
      await page.screenshot({ path: path.join(outputPath, camera.name + ".png") });
    }
    if (errors.length) throw new Error(errors.join("\n"));
    await page.evaluate(() => window.view.dispose());
    const sha256 = contents => createHash("sha256").update(contents).digest("hex");
    const manifest = {
      glbSha256: sha256(asset), rendererSha256: sha256(fs.readFileSync(rendererPath)),
      chromium: browser.version(), angle, width, height, framing, cameras,
      defaultClip: "Idle", defaultTimeMs: 0,
    };
    fs.writeFileSync(path.join(outputPath, "captures.json"), JSON.stringify(manifest, null, 2) + "\n");
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
