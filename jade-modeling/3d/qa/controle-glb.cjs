// Independent GLB import in Chromium. Usage and dependency locations are in RECETTE.md.
const fs = require("node:fs");
const path = require("node:path");
const { createHash } = require("node:crypto");
const { chromium } = require("playwright-core");
const validator = require("gltf-validator");

function compareSourceClips(clips) {
  const packageDir = path.resolve(__dirname,
    "../../assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45");
  const readJson = file => JSON.parse(fs.readFileSync(path.join(packageDir, file), "utf8").replace(/^\uFEFF/, ""));
  const manifest = readJson("Jade_r21_mobile.model3.json");
  const expected = new Map();
  for (const [group, refs] of Object.entries(manifest.FileReferences.Motions)) {
    refs.forEach(({ File }, index) => {
      expected.set(group === "Idle" ? group : group + "_" + "AB"[index], readJson(File).Meta.Duration);
    });
  }
  for (const clip of clips) {
    if (!expected.has(clip.name) || Math.abs(clip.seconds - expected.get(clip.name)) > 1e-4) {
      throw new Error("Missing match for clip name/duration in r21 manifest: " + clip.name);
    }
    expected.delete(clip.name);
  }
  if (expected.size) throw new Error("Missing glTF clips: " + [...expected.keys()].join(", "));
}

async function main() {
  const [assetPath, outputPath, executablePath, diagnosticPlan] = process.argv.slice(2);
  if (!assetPath || !outputPath || !executablePath) {
    throw new Error("Usage: node controle-glb.cjs <asset.glb> <output-dir> <chromium-exe>");
  }
  const threeRoot = path.resolve(__dirname, "../viewer/node_modules/three");
  fs.accessSync(path.join(threeRoot, "build/three.module.js"));
  fs.mkdirSync(outputPath, { recursive: true });
  const asset = fs.readFileSync(assetPath);
  const structural = await validator.validateBytes(new Uint8Array(asset), {
    format: "glb",
    writeTimestamp: false,
    maxIssues: 0,
    externalResourceFunction: async uri => { throw new Error("External URI: " + uri); },
  });
  fs.writeFileSync(path.join(outputPath, "khronos.json"), JSON.stringify(structural, null, 2));
  if (structural.issues.numErrors) throw new Error("Khronos validation failed. See khronos.json");

  const browser = await chromium.launch({
    executablePath, headless: true,
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
  });
  try {
    const page = await browser.newPage({ viewport: { width: 640, height: 720 } });
    const html = '<!doctype html><meta charset="utf-8"><style>*{margin:0}canvas{display:block}</style>'
      + '<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script><body></body>';
    // Serve only the test document, the supplied GLB, and the viewer's installed Three modules.
    await page.route("**/*", async route => {
      const { hostname, pathname } = new URL(route.request().url());
      if (hostname !== "jade.test") return route.abort();
      if (pathname === "/") return route.fulfill({ contentType: "text/html", body: html });
      if (pathname === "/jade.glb") return route.fulfill({ contentType: "model/gltf-binary", body: asset });
      if (pathname.startsWith("/three/") && pathname.endsWith(".js")) {
        const modulePath = path.resolve(threeRoot, "." + pathname.slice(6));
        if (modulePath.startsWith(threeRoot + path.sep)) {
          return route.fulfill({ contentType: "application/javascript", path: modulePath });
        }
      }
      return route.abort();
    });
    await page.goto("http://jade.test/");
    const metrics = await page.evaluate(async () => {
      const T = await import("three");
      const { GLTFLoader } = await import("three/addons/loaders/GLTFLoader.js");
      const gltf = await new GLTFLoader().loadAsync("/jade.glb");
      const scene = new T.Scene();
      scene.background = new T.Color(0xf6f0e9);
      scene.add(gltf.scene);
      scene.add(new T.HemisphereLight(0xffffff, 0xf3eeee, 1.65));
      const light = new T.DirectionalLight(0xffffff, 1.15);
      light.position.set(-2, 4, 3);
      scene.add(light);
      const renderer = new T.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true });
      renderer.setSize(640, 720);
      renderer.setPixelRatio(1);
      document.body.appendChild(renderer.domElement);
      const meshes = [];
      gltf.scene.traverse(obj => { if (obj.isMesh) meshes.push(obj); });
      if (!meshes.length) throw new Error("No mesh in imported scene");
      gltf.scene.updateMatrixWorld(true);
      const bounds = new T.Box3().setFromObject(gltf.scene, true);
      const size = bounds.getSize(new T.Vector3());
      const center = bounds.getCenter(new T.Vector3());
      const camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.005, 30);
      window.drawJade = (degrees, portrait) => {
        const span = size.y * (portrait ? 0.44 : 1.08);
        const y = portrait ? bounds.max.y - span * 0.46 : center.y;
        const a = degrees * Math.PI / 180;
        const radius = Math.max(2, 2 * size.y);
        camera.position.set(center.x + radius * Math.sin(a), y, center.z + radius * Math.cos(a));
        camera.lookAt(center.x, y, center.z);
        camera.top = span / 2;
        camera.bottom = -span / 2;
        camera.left = -span * 640 / (2 * 720);
        camera.right = -camera.left;
        camera.updateProjectionMatrix();
        renderer.render(scene, camera);
      };
      window.drawProfile = (degrees, portrait = false) => {
        const backdrop = scene.background;
        scene.background = null;
        renderer.setClearColor(0, 0);
        window.drawJade(degrees, portrait);
        scene.background = backdrop;
      };
      window.drawShapeProbe = (weights, yaw) => {
        const found = new Set();
        for (const mesh of meshes) {
          for (const [name, index] of Object.entries(mesh.morphTargetDictionary || {})) {
            mesh.morphTargetInfluences[index] = weights[name] || 0;
            if (name in weights) found.add(name);
          }
        }
        const missing = Object.keys(weights).filter(name => !found.has(name));
        if (missing.length) throw new Error("Missing shape targets: " + missing.join(", "));
        window.drawJade(yaw, true);
      };
      // Sample actual deformed vertices in world space, including joints and morphs.
      function points() {
        gltf.scene.updateMatrixWorld(true);
        const result = [];
        for (const mesh of meshes) {
          mesh.skeleton?.update();
          const count = mesh.geometry.attributes.position.count;
          const step = Math.max(1, Math.ceil(count / 64));
          for (let i = 0; i < count; i += step) {
            const point = mesh.getVertexPosition(i, new T.Vector3());
            result.push(mesh.localToWorld(point));
          }
        }
        return result;
      }
      const clips = [];
      const feet = [];
      for (const id of ["foot.L", "foot.R"]) {
        const index = gltf.parser.json.nodes.findIndex(node => node.name === id);
        if (index >= 0) feet.push(await gltf.parser.getDependency("node", index));
      }
      for (const clip of gltf.animations) {
        const mixer = new T.AnimationMixer(gltf.scene);
        const action = mixer.clipAction(clip);
        action.clampWhenFinished = true;
        action.setLoop(T.LoopOnce, 1).play();
        mixer.setTime(0);
        const rest = points();
        const initialFeet = feet.map(foot => foot.getWorldPosition(new T.Vector3()));
        let ankleDrift = 0;
        let maxTravel = 0;
        let peakTime = 0;
        for (let i = 1; i <= 16; i++) {
          const t = clip.duration * i / 16;
          mixer.setTime(t);
          const frame = points();
          feet.forEach((foot, index) => {
            const drift = initialFeet[index].distanceTo(foot.getWorldPosition(new T.Vector3()));
            ankleDrift = Math.max(ankleDrift, drift);
          });
          for (let j = 0; j < frame.length; j++) {
            const d = frame[j].distanceTo(rest[j]);
            if (!Number.isFinite(d)) throw new Error("Non-finite deformed vertex in " + clip.name);
            if (d > maxTravel) {
              maxTravel = d;
              peakTime = t;
            }
          }
        }
        clips.push({ name: clip.name, seconds: clip.duration, tracks: clip.tracks.length,
          maxTravel, peakTime, ankleDrift: feet.length === 2 ? ankleDrift : null });
        mixer.stopAllAction();
        mixer.uncacheRoot(gltf.scene);
      }
      const jointFrames = [];
      for (const name of ["head", "ear.L", "ear.R"]) {
        const index = gltf.parser.json.nodes.findIndex(node => node.name === name);
        if (index < 0) continue;
        const joint = await gltf.parser.getDependency("node", index);
        jointFrames.push({ name, joint, rest: joint.quaternion.clone(),
          basis: joint.parent.getWorldQuaternion(new T.Quaternion()) });
      }
      window.drawClip = (name, time, yaw = 0, suppressed = []) => {
        const clip = T.AnimationClip.findByName(gltf.animations, name);
        if (!clip) throw new Error("Missing clip for reference pose: " + name);
        const mixer = new T.AnimationMixer(gltf.scene);
        const action = mixer.clipAction(clip);
        action.clampWhenFinished = true;
        action.setLoop(T.LoopOnce, 1).play();
        mixer.setTime(time);
        const sampled = {};
        for (const mesh of meshes) {
          for (const [target, index] of Object.entries(mesh.morphTargetDictionary || {})) {
            const weight = mesh.morphTargetInfluences[index];
            if (weight > 0) sampled[target] = Math.max(sampled[target] || 0, weight);
            if (suppressed.includes(target)) mesh.morphTargetInfluences[index] = 0;
          }
        }
        window.drawJade(yaw, true);
        const frontalRoll = {};
        for (const { name, joint, basis, rest } of jointFrames) {
          // Project local joint rotation into the world frontal plane, neutralizing ancestor motion.
          const delta = basis.clone().multiply(joint.quaternion)
            .multiply(rest.clone().invert()).multiply(basis.clone().invert());
          const x = new T.Vector3(1, 0, 0).applyQuaternion(delta);
          frontalRoll[name] = T.MathUtils.radToDeg(Math.atan2(x.y, x.x));
        }
        mixer.stopAllAction();
        mixer.uncacheRoot(gltf.scene);
        return { frontalRollDegrees: frontalRoll, weights: sampled };
      };
      const json = gltf.parser.json;
      window.drawJade(0, true);
      return {
        three: T.REVISION, size: size.toArray(), boundMin: bounds.min.toArray(),
        boundMax: bounds.max.toArray(), meshes: meshes.length,
        triangles: renderer.info.render.triangles, drawCalls: renderer.info.render.calls,
        skins: json.skins?.length || 0, textures: json.textures?.length || 0,
        materials: json.materials?.length || 0, clips,
      };
    });
    const report = {
      sha256: createHash("sha256").update(asset).digest("hex"),
      bytes: asset.length, validator: structural.validatorVersion, browser: browser.version(),
      khronosErrors: structural.issues.numErrors, khronosWarnings: structural.issues.numWarnings,
      ...metrics,
    };
    const output = JSON.stringify(report, null, 2);
    fs.writeFileSync(path.join(outputPath, "review.json"), output);
    console.log(output);
    for (const [file, degrees, portrait] of [
      ["face", 0, true], ["gauche", -35, true], ["droite", 35, true], ["en_pied", 0, false],
      ["profil", 90, true], ["dos", 180, false], ["oblique-60", 60, false],
      ["oblique-120", 120, false], ["oblique-240", 240, false], ["oblique-300", 300, false],
      ["portrait60", 60, true], ["portrait120", 120, true], ["portrait-60", -60, true],
      ["portrait-90", -90, true], ["portrait-120", -120, true],
    ]) {
      await page.evaluate(([angle, head]) => window.drawJade(angle, head), [degrees, portrait]);
      await page.screenshot({ path: path.join(outputPath, file + ".png") });
    }
    for (const degrees of [0, 90, -90, 180]) {
      await page.evaluate(angle => window.drawProfile(angle), degrees);
      await page.screenshot({ path: path.join(outputPath, "silhouette-" + degrees + ".png"), omitBackground: true });
    }
    for (const degrees of [90, -90]) {
      await page.evaluate(angle => window.drawProfile(angle, true), degrees);
      await page.screenshot({ path: path.join(outputPath, "tete-silhouette-" + degrees + ".png"), omitBackground: true });
    }
    const plan = diagnosticPlan ? JSON.parse(fs.readFileSync(diagnosticPlan, "utf8")) : undefined;
    if (plan?.mode === "shapes") {
      const probes = path.join(outputPath, "probes");
      fs.mkdirSync(probes, { recursive: true });
      for (const frame of plan.frames) {
        if (!/^[\w-]+$/.test(frame.name)) throw new Error("Invalid shape probe name");
        await page.evaluate(weights => window.drawShapeProbe(weights, 0), frame.weights);
        await page.screenshot({path: path.join(probes, frame.name + ".png")});
      }
      await page.evaluate(() => window.drawShapeProbe({}, 0));
    }
    if (report.clips.length) {
      compareSourceClips(report.clips.filter(clip => !plan || clip.name !== plan.clip));
      if (plan && plan.mode !== "shapes") {
        const probes = path.join(outputPath, "probes");
        fs.mkdirSync(probes, { recursive: true });
        for (const frame of plan.frames) {
          if (!/^[\w-]+$/.test(frame.name)) throw new Error("Invalid pose name in diagnostic plan");
          const angles = frame.name === "parole-clin" ? [0, -35, 35] : [0];
          for (const yaw of angles) {
            await page.evaluate(([name, time, yaw]) => window.drawClip(name, time, yaw), [plan.clip, frame.time, yaw]);
            const filename = frame.name + (yaw ? "_" + yaw : "") + ".png";
            await page.screenshot({ path: path.join(probes, filename) });
          }
        }
      }
      const keyPoses = {};
      for (const [clip, time, label, suppressed] of [
        ["Playful_A", 0.4, "clin", ["blinkRight"]], ["Curious_A", 0.48, "oreille-R"],
        ["Curious_A", 1.28, "oreille-L"], ["Surprised_A", 0.4, "surprise-A"],
        ["Surprised_B", 0.47, "surprise-B"],
        ["Sad_B", 1.07, "larme", ["tearGlint"]],
        ["Surprised_A", 0.30, "sursaut", ["irisSmall", "mouthRound"]],
        ["Surprised_B", 0.30, "retenue", ["irisSmall", "mouthQuietLine"]],
        ["Serious_A", 0.43, "point", ["hairCenterLeftPositive", "hairCenterLeftNegative",
                                        "hairCenterRightPositive", "hairCenterRightNegative"]],
        ["Angry_A", 0.43, "refus", ["refusalLeft", "refusalRight"]],
      ]) {
        const pose = await page.evaluate(([name, t]) => window.drawClip(name, t), [clip, time]);
        keyPoses[label] = { clip, time, ...pose };
        await page.screenshot({ path: path.join(outputPath, label + ".png") });
        if (label === "clin") {
          for (const yaw of [90, -90]) {
            await page.evaluate(([name, t, angle]) => window.drawClip(name, t, angle), [clip, time, yaw]);
            await page.screenshot({ path: path.join(outputPath, "clin-profil-" + yaw + ".png") });
          }
        }
        if (suppressed) {
          await page.evaluate(([name, t, targets]) => window.drawClip(name, t, 0, targets), [clip, time, suppressed]);
          await page.screenshot({ path: path.join(outputPath, label + "-sans.png") });
        }
      }
      fs.writeFileSync(path.join(outputPath, "key-poses.json"), JSON.stringify(keyPoses, null, 2));
    }
    if (report.clips.some(clip => !(clip.maxTravel > 1e-6))) {
      throw new Error("A sampled clip leaves all observed mesh vertices stationary");
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
