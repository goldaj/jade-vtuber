// One still per camera, using the renderer and texture budget shipped to the phone.
const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");
const { chromium } = require("playwright-core");

const cameras = [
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

async function main() {
  const [assetPath, outputPath, executablePath] = process.argv.slice(2);
  if (!assetPath || !outputPath || !executablePath) {
    throw new Error("Usage: node controle-visage-ar.cjs <asset.glb> <output-dir> <chromium-exe>");
  }
  const rendererPath = path.resolve(__dirname, "../../../src/jade_runtime/mobile_web/ar-lite-renderer.js");
  const asset = fs.readFileSync(assetPath);
  fs.mkdirSync(outputPath, { recursive: true });
  const width = 480, height = 640;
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
        const offset = [sy * cp, sp, cy * cp].map(value => value * framing.radius);
        const [x, y, z] = framing.target.map((t, i) => t + offset[i]);
        // Keep the eye point fixed. Tilt only the close-up lens so the chin and neck fit.
        offset[1] += camera.aimBelowMetres ?? 0;
        const length = Math.hypot(...offset);
        const back = offset.map(value => value / length);
        const up = [-sy * back[1], Math.hypot(back[0], back[2]), -cy * back[1]];
        const ty = Math.tan((camera.verticalFov ?? framing.verticalFov) * Math.PI / 360);
        if (camera.clip) {
          window.view.setAvatarState({ clip: camera.clip, phase: "accent", sequence: 1,
            startedAt: 0, speaking: true, mouthOpen: camera.mouthOpen });
        }
        return window.view.render({
          basis: { back, right: [cy, 0, -sy], up },
          pose: { x, height: y, z }, optics: { tx: ty * width / height, ty },
          anchor: { x: 0, z: 0, yaw: 0 }, time: camera.timeMs ?? 0, width, height,
        });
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
