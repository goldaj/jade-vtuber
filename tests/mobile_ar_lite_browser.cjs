/* Optional hardware-independent acceptance run.
 * NODE_PATH must resolve playwright-core; CHROMIUM_PATH selects a compatible browser.
 * For a Windows GPU run, set JADE_AR_QA_GPU=d3d11. CI uses SwiftShader.
 * From the repository root: node tests/mobile_ar_lite_browser.cjs [screenshot directory]
 */
"use strict";
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const { gzipSync } = require("node:zlib");
const fs = require("node:fs/promises");
const path = require("node:path");
const { chromium } = require("playwright-core");
const camera = require("./fixtures/ar-lite-camera.js");
const root = path.resolve(__dirname, "..");
const { PNG } = require("playwright-core/lib/utilsBundle");

// Real HTTP gateway, salon, scripts, model and service worker, on an ephemeral
// loopback port. No speech, remote vision or model-inference provider is started.
const gatewayFixture = `
import asyncio, os, sys
from src.jade_runtime.mobile_gateway import MobileGateway
async def run():
    gateway = MobileGateway(None, None, token="x"*40, second_model_dir=os.environ.get("TEST_LIVE2D_R21"),
                            vendor_dir=os.environ.get("TEST_LIVE2D_VENDOR"))
    async with await asyncio.start_server(gateway._accept, "127.0.0.1", 0) as server:
        print(server.sockets[0].getsockname()[1], flush=True)
        await asyncio.to_thread(sys.stdin.readline)
asyncio.run(run())
`;

function installCamera({width, height, initial}) {
  const canvas = Object.assign(document.createElement("canvas"), {width, height});
  // Keep the synthetic source in CPU memory. An accelerated captureStream
  // on Windows can expand limited-range video luma a second time, making
  // even a stationary frame disagree with its own greyscale reference.
  const ctx = canvas.getContext("2d", {alpha:false, willReadFrequently:true});
  const pixels = ctx.createImageData(canvas.width, canvas.height);
  let stream, requested, submitted, awaitingPresentation = false, requests = 0, counter = 0;
  const recentViews = [];
  const camera = window.testARCamera = {
    latest:null,
    csp:[],
    sensorImageMismatches:0,
    trace:{events:[], images:{}, truncated:false},
    queue({angle, blank, range, tilt, encoded}) {
      requested = {angle, blank, range, tilt, grey:Uint8Array.from(atob(encoded), c => c.charCodeAt(0))};
      return counter;
    },
    get stopped() { return stream?.getVideoTracks().every(track => track.readyState === "ended"); },
    get requests() { return requests; }
  };
  document.addEventListener("securitypolicyviolation", event => {
    camera.csp.push({directive:event.effectiveDirective, blocked:event.blockedURI.split(":")[0]});
  });
  // The orientation feed below belongs to this fixture. New Chromium builds
  // ask for the absent host sensor even when all events are synthetic.
  Object.defineProperty(window.DeviceOrientationEvent, "requestPermission", {value:async () => "granted"});
  camera.queue(initial);
  Object.defineProperty(navigator.mediaDevices, "getUserMedia", {value:async constraints => {
    if (constraints.audio || constraints.video?.facingMode?.exact !== "environment")
      throw new Error("The AR route must only request the rear-facing camera");
    requests++;
    awaitingPresentation = false;
    stream = canvas.captureStream(0);
    return stream;
  }});
  setInterval(() => {
    const track = stream?.getVideoTracks()[0];
    if (track?.readyState !== "live" || awaitingPresentation) return;
    const video = document.querySelector("#ar-lite-video");
    // Keep at most one frame in flight. Once the previous frame is presented,
    // submit the prepared image and its matching sensor reading in the same task.
    // A Playwright call between frames only queues the next exposure.
    if (requested !== submitted) {
      submitted = requested;
      recentViews.unshift(submitted);
      if (recentViews.length > 3) recentViews.pop();
      for (let i = 0; i < submitted.grey.length; i++) {
        pixels.data[4*i] = pixels.data[4*i+1] = pixels.data[4*i+2] = submitted.grey[i];
        pixels.data[4*i+3] = 255;
      }
    }
    awaitingPresentation = true;
    video.requestVideoFrameCallback(() => { if (track.readyState === "live") awaitingPresentation = false; });
    window.dispatchEvent(new DeviceOrientationEvent("deviceorientation", {alpha:submitted.angle, beta:submitted.tilt, gamma:0}));
    track.requestFrame();
    ctx.putImageData(pixels, 0, 0);
  }, 50);
  // Observe the real Worker and its real frame IDs without replacing its response.
  const NativeWorker = window.Worker;
  window.Worker = class extends NativeWorker {
    constructor(url, options) {
      super(url, options);
      if (!String(url).includes("ar-lite-worker")) return;
      const angles = new Map(), send = this.postMessage.bind(this);
      const {events, images} = camera.trace;
      events.push({kind:"start"});
      this.postMessage = (data, ...rest) => {
        if (data.kind === "frame") {
          const {grey, ...frame} = data.frame, right = frame.basis.right;
          const measured = Math.atan2(-right[2], right[0]) * 180 / Math.PI;
          const angle = (Math.round(measured) + 360) % 360;
          const source = recentViews.map(view => {
            let sum = 0, n = 0;
            for (let i = 23; i < grey.length; i += 97) {sum += Math.abs(grey[i] - view.grey[i]); n++;}
            return {angle:view.angle, blank:view.blank, range:view.range, tilt:view.tilt, meanError:Math.round(100*sum/n)/100};
          }).sort((a,b) => a.meanError - b.meanError);
          const best = source[0];
          const pitch = Math.acos(Math.max(-1,Math.min(1,frame.basis.back[1]))) * 180/Math.PI;
          const aligned = best && !best.blank && best.meanError < 3 && best.angle % 360 === angle &&
            Math.abs(pitch-best.tilt) < .20;
          if (best && !best.blank && !aligned) camera.sensorImageMismatches++;
          const record = {kind:"frame", frame, angle, source, aligned};
          angles.set(frame.id, record);
          // Only the generated floor is recorded. Deduplicate identical frames
          // and keep enough history to rebuild the whole keyframe map on failure.
          if (events.length < 2400 && !camera.trace.truncated) {
            let hash = 2166136261, low = 255, high = 0;
            for (const pixel of grey) {
              hash = Math.imul(hash ^ pixel, 16777619);
              low = Math.min(low, pixel); high = Math.max(high, pixel);
            }
            const key = String(hash >>> 0);
            if (!(key in images)) {
              if (Object.keys(images).length >= 600) camera.trace.truncated = true;
              else images[key] = btoa(String.fromCharCode(...grey));
            }
            Object.assign(record, {image:key, low, high});
            events.push(record);
          } else camera.trace.truncated = true;
        } else if (data.kind === "pin") events.push(data);
        send(data, ...rest);
      };
      this.addEventListener("message", ({data}) => {
        if (data.kind === "result") {
          const record = angles.get(data.id);
          if (!record) return;
          record.result = data.result;
          const angle = record.angle, range = record.source[0]?.range;
          const sustained = record.aligned && data.result
            ? (camera.latest?.angle === angle && camera.latest.range === range ? camera.latest.sustained + 1 : 1) : 0;
          camera.latest = {angle, range, result:data.result, count:++counter, sustained};
          angles.delete(data.id);
        }
      });
    }
  };
}

function colouredPixels(buffer) {
  const {width, height, data} = PNG.sync.read(buffer);
  // The phone layout can leave a coloured border above the grey camera image.
  // Use the occupied run of scanlines with the most coloured pixels so a
  // detached border cannot move the head measurement above the actual face.
  let band = null;
  let silhouette = { pixels: 0, left: width, right: 0, top: height, bottom: 0 };
  for (let y = 3; y < height - 3; y++) {
    let rowPixels = 0, rowLeft = width, rowRight = 0;
    for (let x = 20; x < width - 20; x++) {
      const i = 4 * (y * width + x);
      const r = data[i], g = data[i + 1], b = data[i + 2];
      if (Math.max(r, g, b) - Math.min(r, g, b) <= 24) continue;
      rowPixels++;
      rowLeft = Math.min(rowLeft, x); rowRight = x;
    }
    if (!rowPixels) {
      band = null;
      continue;
    }
    if (!band) band = { pixels: 0, left: rowLeft, right: rowRight, top: y, bottom: y };
    band.pixels += rowPixels;
    band.left = Math.min(band.left, rowLeft);
    band.right = Math.max(band.right, rowRight);
    band.bottom = y;
    if (band.pixels > silhouette.pixels) silhouette = band;
  }
  const {pixels, left, right, top, bottom} = silhouette;
  // Jade's painted face is visible from the front and obscured by her hair
  // from behind. Ignore the room's rounded corners and the pale grey floor.
  let skin = 0, head = 0;
  for (let y = top + Math.round((bottom-top)*.05); y < top + (bottom-top)*.29; y++)
    for (let x = left; x <= right; x++) {
      const i = 4 * (y * width + x), r = data[i], g = data[i+1], b = data[i+2];
      if (Math.max(r, g, b) - Math.min(r, g, b) <= 24) continue;
      head++;
      if (r > 130 && r > 1.04*g && r > 1.07*b) skin++;
    }
  return {pixels, width, height, left, right, top, bottom, faceSkin:skin / Math.max(1,head)};
}

async function writeTurnaround(output, photos) {
  const views = photos.map(colouredPixels);
  const cellWidth = 40 + Math.max(...views.map(v => v.right - v.left + 1));
  const cellHeight = 32 + Math.max(...views.map(v => v.bottom - v.top + 1));
  const sheet = new PNG({width:cellWidth*photos.length, height:cellHeight});
  sheet.data.fill(255);
  photos.forEach((buffer, index) => {
    const image = PNG.sync.read(buffer), v = views[index];
    const x = Math.max(0, Math.min(image.width-cellWidth, Math.floor((v.left+v.right-cellWidth)/2)));
    const y = Math.max(0, Math.min(image.height-cellHeight, v.top-16));
    PNG.bitblt(image, sheet, x, y, cellWidth, cellHeight, index*cellWidth, 0);
  });
  await fs.writeFile(path.join(output, "face-profil-dos-profil.png"), PNG.sync.write(sheet));
}

async function main() {
  const output = process.argv[2] && path.resolve(process.argv[2]);
  if (output) await fs.mkdir(output, {recursive:true});
  const gateway = spawn(process.env.PYTHON || "python", ["-u", "-c", gatewayFixture], {
    cwd:root, windowsHide:true, stdio:["pipe","pipe","inherit"]
  });
  let browser, page;
  try {
    const port = await Promise.race([
      once(gateway.stdout, "data").then(([data]) => Number(data.toString().trim())),
      once(gateway, "exit").then(([code]) => {throw new Error("Test gateway exited: " + code);})
    ]);
    assert(port > 0);
    browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH, args:[
      ...(process.env.JADE_AR_QA_GPU === "d3d11" ?
        ["--use-gl=angle", "--use-angle=d3d11", "--enable-gpu", "--disable-software-rasterizer"] :
        ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]),
      "--autoplay-policy=no-user-gesture-required"
    ]});
    const context = await browser.newContext({viewport:{width:393, height:873}, isMobile:true,
      hasTouch:true, deviceScaleFactor:1});
    const scene = camera();
    const exposure = (angle, blank = false, range = scene.radius, tilt = 60) => ({angle, blank, range, tilt,
      encoded:Buffer.from(scene.frame(angle, blank, range, tilt).grey).toString("base64")});
    await context.addInitScript(installCamera, {width:scene.width, height:scene.height, initial:exposure(0)});
    page = await context.newPage();
    const queueView = (angle, blank = false, range, tilt) =>
      page.evaluate(view => testARCamera.queue(view), exposure(angle, blank, range, tilt));
    const errors = [], downloads = [];
    page.on("pageerror", e => errors.push(e.message));
    context.on("response", response => {
      if (response.url().includes("/ar/public-v1/")) downloads.push(response.status());
    });
    await page.goto("http://127.0.0.1:" + port);
    await page.locator("#auth-token").fill("x".repeat(40));
    await page.locator('#auth-form button[type="submit"]').click();
    const button = page.locator("#ar-lite-toggle");
    await page.waitForFunction(() => window.JadeARLite && window.JadeAvatar && !document.querySelector("#ar-lite-toggle").disabled);
    await page.waitForFunction(() => Boolean(navigator.serviceWorker.controller));
    assert.equal(await page.evaluate(() => testARCamera.requests), 0);
    assert.equal(downloads.length, 0, "opening the salon must not fetch the AR model");
    await button.click();
    await page.waitForFunction(() => (window.JadeARLite.placement?.tracking && window.JadeARLite.visible) ||
      !document.querySelector("#ar-lite-error").hidden, null, {timeout:90000});
    assert(await page.evaluate(() => window.JadeARLite.active && window.JadeARLite.visible),
      await page.locator("#ar-lite-error").textContent());
    const placement = () => page.evaluate(() => window.JadeARLite.placement);
    const reference = await placement();
    assert.equal(await page.evaluate(() => window.JadeAvatar.bodyState.model), "jade-3d");
    assert(downloads.some(status => status === 200 || status === 206), "GLB must come from the gateway");
    const stage = page.locator("#ar-lite-stage"), canvas = page.locator("#ar-lite-canvas");
    async function capture(name) {
      // Hide controls in photographic evidence only. The grey floor makes the
      // coloured model silhouette measurable independently of a debug flag.
      const controls = page.locator(".ar-lite-tools,.room-bottom,.topbar");
      await controls.evaluateAll(nodes => nodes.forEach(node => { node.style.visibility = "hidden"; }));
      let buffer;
      try { buffer = await stage.screenshot({path:output && path.join(output, name + ".png")}); }
      finally { await controls.evaluateAll(nodes => nodes.forEach(node => { node.style.removeProperty("visibility"); })); }
      const stats = colouredPixels(buffer);
      assert(stats.pixels > stats.width * stats.height * .012, name + " lost the visible model: " + JSON.stringify(stats));
      return buffer;
    }
    if (output) await page.screenshot({path:path.join(output, "salon.png")});
    const toolsOverlap = await page.evaluate(() => {
      const tools = document.querySelector(".ar-lite-tools").getBoundingClientRect();
      const model = document.querySelector(".ar-lite-model-layer").getBoundingClientRect();
      return tools.height > 0 && tools.bottom > model.top && model.bottom > tools.top;
    });
    assert(!toolsOverlap, "AR controls covered the model in the home view");
    const front = await capture("front"), photos = [front];
    assert.deepEqual(await page.evaluate(() => testARCamera.csp.filter(rule => rule.blocked === "blob")), [],
      "the real gateway CSP blocked embedded GLB textures");
    const response = await page.evaluate(() => {
      const avatar = window.JadeAvatar;
      const accepted = avatar.applyBodyCommand({version:1, kind:"intent", value:"surprised"}, {variant:"B", deferMotion:true});
      const before = avatar.arMotionState.clip;
      avatar.setSpeaking(true);
      avatar.setMouth(.85);
      avatar.startReplyMotion();
      return {accepted:accepted.status, before};
    });
    assert.deepEqual(response, {accepted:"accepted", before:"Idle"});
    await page.waitForFunction(() => window.JadeAvatar.bodyState.phase === "started" &&
      window.JadeAvatar.arMotionState.clip === "Surprised_B" && window.JadeAvatar.arMotionState.mouthOpen === .85);
    const speaking = await capture("surprise-B-parole");
    const initialPixels = PNG.sync.read(front).data, speakingPixels = PNG.sync.read(speaking).data;
    let changed = 0;
    for (let i = 0; i < initialPixels.length; i += 4) {
      if (Math.abs(initialPixels[i] - speakingPixels[i]) + Math.abs(initialPixels[i+1] - speakingPixels[i+1])
        + Math.abs(initialPixels[i+2] - speakingPixels[i+2]) > 50) changed++;
    }
    assert(changed > 70, "animation did not change the rendered pixels against the stationary floor");
    await page.evaluate(() => {
      const avatar = window.JadeAvatar;
      avatar.setSpeaking(false);
      avatar.setMouth(0);
      avatar.finishReply(true);
    });
    await page.waitForFunction(() => window.JadeAvatar.arMotionState.clip === "Idle");
    assert.deepEqual((await placement()).anchor, reference.anchor, "speaking shifted the floor placement");
    await queueView(0, true);
    await page.waitForFunction(() => !window.JadeARLite.placement?.tracking && window.JadeARLite.visible);
    assert.deepEqual((await placement()).anchor, reference.anchor);
    await capture("tracking-loss");
    await queueView(0);
    await page.waitForFunction(() => window.JadeARLite.placement?.tracking);
    let worstMetres = 0, endMetres = 0;
    for (let angle = 2; angle <= 360; angle += 2) {
      const previous = await queueView(angle);
      const measured = await page.waitForFunction(({angle, previous}) => {
        const latest = testARCamera.latest;
        if (latest?.angle === angle % 360 && latest.count > previous && latest.sustained >= 2 && latest.result?.inliers >= 8)
          return latest.result.pose;
        return null;
      }, {angle, previous}, {polling:50, timeout:15000});
      const observed = await measured.jsonValue();
      await measured.dispose();
      const ideal = scene.frame(angle);
      endMetres = Math.hypot(observed.x - ideal.x, observed.z - ideal.z);
      worstMetres = Math.max(endMetres, worstMetres);
      assert.deepEqual((await placement()).anchor, reference.anchor, "world anchor changed at " + angle);
      if (angle % 90 === 0) {
        const view = await capture("orbit-" + angle);
        if (angle < 360) photos.push(view);
        console.log("Orbit", angle, "camera error (cm)", (endMetres * 100).toFixed(1));
      }
    }
    if (output) await writeTurnaround(output, photos);
    const frontFace = colouredPixels(front).faceSkin, backFace = colouredPixels(photos[2]).faceSkin;
    assert(frontFace > .07 && backFace < frontFace*.65,
      "the back view still shows the face: " + JSON.stringify({frontFace, backFace}));
    assert(worstMetres < .16, "excessive camera drift on synthetic floor: " + worstMetres);
    // Hold the original anchor. The test only supplies greyscale pictures and
    // attitude to the application. Check the real rendered silhouette too:
    // an immutable anchor with a frozen camera would otherwise pass.
    let approachError = 0;
    const rangeViews = [front], ranges = [];
    const nearest = 1.05, steps = 18;
    for (let i=1; i<=steps*2; ++i) {
      const t = 1 - Math.abs(steps-i)/steps;
      const range = scene.radius + (nearest-scene.radius)*t, tilt = 60+7*t;
      const previous = await queueView(0, false, range, tilt);
      await page.waitForFunction(({range,previous}) => {
        const last = testARCamera.latest;
        return last?.range === range && last.count > previous && last.sustained >= 2 &&
          last.result?.inliers >= 8 && window.JadeARLite.placement?.tracking;
      }, {range,previous}, {polling:50,timeout:15000});
      const {pose,anchor} = await placement();
      assert.deepEqual(anchor, reference.anchor, "approach moved the ground anchor");
      const error = Math.hypot(pose.x, pose.z-(range-scene.radius), pose.height-scene.cameraHeight);
      const measured = Math.hypot(anchor.x-pose.x,anchor.z-pose.z);
      ranges.push({target:range,measured,error});
      approachError = Math.max(approachError,error);
      if (i===steps || i===2*steps) rangeViews.push(await capture(i===steps ? "near" : "return"));
    }
    const heights = rangeViews.map(colouredPixels).map(v => v.bottom - v.top + 1);
    assert(heights[1] > 1.4*heights[0], "approaching should enlarge the real GLB: " + heights);
    assert(Math.abs(heights[2]-heights[0]) < 12, "scale did not return after walking back: " + heights);
    assert(approachError < .10, "approach/retreat camera error " + approachError);
    const approach = {maxErrorCm:+(approachError*100).toFixed(1), silhouettePx:heights,
      metres:[scene.radius,ranges[steps-1].measured,ranges.at(-1).measured].map(v=>+v.toFixed(2))};
    if (output) {
      // No rescaling or recentering between the three photographs.
      const {width, height} = PNG.sync.read(rangeViews[0]);
      const sheet = new PNG({width:width*rangeViews.length, height});
      rangeViews.forEach((v,i)=>PNG.bitblt(PNG.sync.read(v),sheet,0,0,width,height,i*width,0));
      await fs.writeFile(path.join(output, "approche.png"), PNG.sync.write(sheet));
      await fs.writeFile(path.join(output, "distances.json"), JSON.stringify(ranges, null, 2));
    }
    const box = await canvas.boundingBox();
    await page.touchscreen.tap(box.x + .70 * box.width, box.y + .68 * box.height);
    await page.waitForFunction(anchor => {
      const next = window.JadeARLite.placement?.anchor;
      return next && Math.hypot(next.x - anchor.x, next.z - anchor.z) > .25;
    }, reference.anchor);
    await capture("after-tap");
    await page.locator('[data-view-target="chat"]').click();
    await page.waitForFunction(() => !window.JadeARLite.active && testARCamera.stopped);
    assert.equal(await page.locator(".ar-lite-model-layer").count(), 0);
    await page.locator('[data-view-target="home"]').click();
    assert.equal(await page.evaluate(() => testARCamera.requests), 1);
    const cached = await page.evaluate(async () => {
      const url = document.querySelector("#ar-lite-canvas").dataset.modelUrl;
      return Boolean(await caches.match(url));
    });
    assert(cached, "verified model missing from the service worker cache");
    await button.click();
    await page.waitForFunction(() => window.JadeARLite.active && testARCamera.latest?.result);
    assert.equal(await placement(), null, "new camera session reused an unconfirmed floor placement");
    const restartedBox = await canvas.boundingBox();
    await page.touchscreen.tap(restartedBox.x + .50 * restartedBox.width, restartedBox.y + .68 * restartedBox.height);
    await page.waitForFunction(() => window.JadeARLite.visible);
    await button.click();
    await page.waitForFunction(() => !window.JadeARLite.active && testARCamera.stopped);
    assert.deepEqual(errors, [], "uncaught page errors");
    const metrics = {model:"Jade 3D", orbit:360, approach, maxCameraErrorCm:+(100*worstMetres).toFixed(1),
      returnCameraErrorCm:+(100*endMetres).toFixed(1), animatedPixels:changed, frontFace, backFace,
      glbResponses:downloads.length, sensorImageMismatches:await page.evaluate(() => testARCamera.sensorImageMismatches),
      camera:"synthetic"};
    console.log(JSON.stringify(metrics));
    if (output) await fs.writeFile(path.join(output, "metrics.json"), JSON.stringify(metrics, null, 2));
  } catch (error) {
    if (page) console.error("Last AR state", await page.evaluate(() => ({status:document.querySelector("#ar-lite-status")?.textContent,
      error:document.querySelector("#ar-lite-error")?.textContent, phase:window.JadeARLite?.phase,
      placement:window.JadeARLite?.placement, latest:window.testARCamera?.latest})).catch(() => null));
    if (output && page) {
      const trace = await page.evaluate(() => window.testARCamera?.trace).catch(() => null);
      if (trace) {
        await fs.writeFile(path.join(output, "synthetic-tracker.json.gz"), gzipSync(JSON.stringify(trace)));
        console.error("Last synthetic observation", trace.events.at(-1));
      }
    }
    throw error;
  } finally {
    await browser?.close();
    gateway.stdin.end("\n");
  }
}
main().catch(error => {console.error(error); process.exitCode = 1;});
