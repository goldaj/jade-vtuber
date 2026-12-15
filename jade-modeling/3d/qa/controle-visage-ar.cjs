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

async function main() {
  const [assetPath, outputPath, executablePath, suite = "visage", selectedNames] = process.argv.slice(2);
  const suites = { visage: faceCameras, yeux: eyeViews, contour: contourViews, dessin: drawingViews,
    frange: bangViews, "frange-flexion": bangTurn, souffle: breathViews, "souffle-anime": breathMotion,
    "souffle-cycle": breathCycle };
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
  fs.mkdirSync(outputPath, { recursive: true });
  const [width, height] = suite === "souffle-cycle" ? [720, 960] : [480, 640];
  const framing = { target: [0, 1.15, .02], radius: .38, verticalFov: 70 };
  const browser = await chromium.launch({
    executablePath, headless: true,
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
      "--num-raster-threads=1", "--renderer-process-limit=1"],
  });
  try {
    const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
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
    await page.evaluate(async () => {
      const { createARView } = await import("/renderer.js");
      window.view = createARView(document.querySelector("canvas"));
      await window.view.load({ url: "/jade.glb" });
      window.view.setAvatarState({ clip: "Idle", sequence: 0 });
    });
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
          anchor: { x: 0, z: 0, yaw: 0 }, time: camera.timeMs ?? 0, width, height,
        };
        if (camera.clip) {
          if (window.previousClip && window.previousClip !== camera.clip) {
            // End the previous wink before sampling a different baked gesture.
            window.view.setAvatarState({ phase: "idle", phaseChangedAt: 0, sequence: 0 });
            window.view.render(frame);
          }
          window.view.setAvatarState({ clip: camera.clip, phase: "accent", sequence: camera.sequence ?? camera.timeMs,
            startedAt: 0, speaking: true, mouthOpen: camera.mouthOpen });
          window.previousClip = camera.clip;
        }
        return window.view.render(frame);
      }, { camera, width, height, framing });
      if (!visible) throw new Error("GLB absent du cadre " + camera.name);
      await page.screenshot({ path: path.join(outputPath, camera.name + ".png") });
    }
    await page.evaluate(() => window.view.dispose());
    const sha256 = contents => createHash("sha256").update(contents).digest("hex");
    const manifest = {
      glbSha256: sha256(asset), rendererSha256: sha256(fs.readFileSync(rendererPath)),
      chromium: browser.version(), width, height, framing, cameras,
      defaultClip: "Idle", defaultTimeMs: 0,
    };
    fs.writeFileSync(path.join(outputPath, "captures.json"), JSON.stringify(manifest, null, 2) + "\n");
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
