/* Private salon AR. The camera images and floor map live only in this session. */
"use strict";
(() => {
  const button = document.getElementById("ar-lite-toggle"), room = document.querySelector(".room"),
    shell = document.querySelector(".shell"), stage = document.getElementById("ar-lite-stage"),
    video = document.getElementById("ar-lite-video"), canvas = document.getElementById("ar-lite-canvas"),
    info = document.getElementById("ar-lite-status"), replace = document.getElementById("ar-lite-replace"),
    height = document.getElementById("ar-lite-height"), heightValue = document.getElementById("ar-lite-height-value");
  const C = window.JadeARLiteCore;
  if (!button || !room || !shell || !stage || !video || !canvas || !info || !replace || !height || !heightValue || !C) return;
  const ctx = canvas.getContext("2d", {alpha:true});
  if (!ctx) { button.title = "Rendu AR indisponible"; return; }

  // One exposure in flight, normally every other frame on a 30 Hz camera.
  const MAX_AGE = 310, INTERVAL = 50, VIDEO_GRACE = 200;
  const lightGraphics = navigator.hardwareConcurrency <= 4 || navigator.deviceMemory <= 4 ||
    navigator.connection?.saveData === true;
  const frameMs = 1000 / (lightGraphics ? 30 : 60);
  let session = null, phase = "off", sequence = 0, requiresTap = false, tap = null;
  let lastText = "", visible = false;
  const eligible = () => !document.hidden && (shell.dataset.view === "home" || shell.classList.contains("is-room-only"));
  const supported = () => Boolean(window.isSecureContext && navigator.mediaDevices?.getUserMedia && window.DeviceOrientationEvent && window.Worker);
  function status(s) { if (s !== lastText) { lastText = s; info.textContent = s; } }
  function notify(s, message) { s.notice = message; s.noticeUntil = performance.now() + 1800; status(message); }
  function setVisible(value) {
    if (value === visible) return;
    visible = value;
    room.dispatchEvent(new Event("jade-ar-visibility", {bubbles:true}));
  }
  function change(next) {
    const wasOn = phase === "on", on = next === "on";
    phase = next;
    button.textContent = on ? "AR ON" : next === "starting" ? "Chargement AR · Annuler" : "AR OFF";
    button.setAttribute("aria-pressed", String(on));
    stage.hidden = !on;
    if (on) room.dataset.arActive = "true"; else delete room.dataset.arActive;
    if (on !== wasOn) room.dispatchEvent(new Event("jade-ar-changed", {bubbles:true}));
  }
  function stopTracks(stream) { for (const track of stream?.getTracks?.() || []) try { track.stop(); } catch (_) {} }
  function stopWorker(s) {
    if (s.worker) { s.worker.onmessage = s.worker.onerror = null; s.worker.terminate(); s.worker = null; }
    s.pending = null;
  }
  function stop(message = "") {
    const s = session;
    session = null; tap = null; setVisible(false); change("off");
    if (s) {
      // The private floor map is discarded when closing the camera, including on lock.
      // A new camera origin after returning cannot silently replace the old placement.
      if (s.anchor) requiresTap = true;
      s.controller.abort();
      if (s.raf !== null) cancelAnimationFrame(s.raf);
      clearTimeout(s.timeout);
      if (s.videoCallback != null) video.cancelVideoFrameCallback?.(s.videoCallback);
      if (s.orientation) window.removeEventListener("deviceorientation", s.orientation);
      if (s.onMotion) window.removeEventListener("devicemotion", s.onMotion);
      s.samples.length = s.motion.length = 0;
      stopWorker(s); stopTracks(s.stream);
      s.view?.dispose(); s.layer?.remove();
      for (const buffer of [...s.buffers, s.greyCanvas]) { buffer.width = 0; buffer.height = 0; }
    }
    video.pause(); video.srcObject = null; ctx.clearRect(0, 0, canvas.width, canvas.height);
    button.title = message || "Activer la réalité augmentée Lite";
    const error = document.getElementById("ar-lite-error");
    if (error && message) { error.textContent = message; error.hidden = false; }
  }
  function trackingFailure(s) {
    stopWorker(s); s.matched = null;
    if (!s.anchor) { stop("Suivi du sol indisponible. Retour à la chambre."); return; }
    notify(s, "Suivi interrompu · touche le sol pour replacer Jade.");
  }
  function createWorker(s) {
    stopWorker(s);
    const worker = new Worker("/assets/ar-lite-worker.js");
    s.worker = worker; s.matched = s.displayed = null; s.lastCapture = -Infinity; s.lastVideoTime = -1;
    worker.onmessage = ({data}) => {
      if (session !== s || s.worker !== worker) return;
      if (data.kind === "pin") return; // Pin improves future loop closure. The selected location is already fixed.
      if (data.kind === "error") { trackingFailure(s); return; }
      if (data.kind !== "result" || s.pending?.id !== data.id) return;
      const frame = s.pending; s.pending = null;
      // Sensor callbacks may lead the video by a frame. Keep the genuinely
      // matched preview for at most 200 ms, without applying the
      // new rotation to those old pixels. Real loss still shows the live camera.
      if (data.waitingForVideo && s.matched && performance.now() - s.matched.time < VIDEO_GRACE) {
        s.matched.waitingForPixels = true; return;
      }
      if (!data.result || performance.now() - frame.time > MAX_AGE) { s.matched = null; return; }
      // Render, touch and measurement must use the very same attitude, even
      // when the worker matched delayed pixels to a previous sensor sample.
      const basis = frame.candidates?.[data.result.lag] ?? frame.basis;
      s.matched = {...frame, basis, pose:data.result.pose, inliers:data.result.inliers, source:data.result.source};
    };
    worker.onerror = () => { if (session === s && s.worker === worker) trackingFailure(s); };
  }
  function resize(surface, width, height) {
    if (surface.width !== width || surface.height !== height) { surface.width = width; surface.height = height; return true; }
    return false;
  }
  function screenAngle() { return window.screen?.orientation?.angle ?? window.orientation ?? 0; }
  function sensorTime(event) {
    const now = performance.now(), stamp = event.timeStamp;
    return Number.isFinite(stamp) && stamp > now-500 && stamp <= now+5 ? stamp : now;
  }
  function recordMotion(s, event) {
    if (session !== s || phase !== "on") return;
    const complete = a => a && [a.x, a.y, a.z].every(Number.isFinite);
    const linear = complete(event.acceleration);
    const raw = linear ? event.acceleration : event.accelerationIncludingGravity;
    if (!complete(raw)) return;
    const time = sensorTime(event);
    if (s.motion.length && time <= s.motion.at(-1).time) return;
    s.motion.push({time, x:raw.x, y:raw.y, z:raw.z, gravity:!linear});
    if (s.motion.length > 64) s.motion.shift();
  }
  function motionAt(s, stamp) {
    // Device axes are physical axes, independent of screen rotation. Align
    // them at the sample's own time, not the presentation of a later image.
    const motion = [];
    for (const sample of s.motion) {
      const {time, x, y, z, gravity} = sample;
      if (time > stamp || time <= stamp-500 || time < s.samples[0].time-40 ||
          time > s.samples.at(-1).time+40) continue;
      const b = C.basisAt(s.samples, time, 0);
      if (!b) continue;
      const a = b.right.map((v,i) => x*v + y*b.up[i] + z*b.back[i]);
      if (gravity) a[1] -= 9.80665;
      if (Math.hypot(...a) <= 24) motion.push({time, a});
    }
    return motion;
  }
  function capture(s, now, metadata) {
    const mediaTime = metadata?.mediaTime ?? video.currentTime;
    if (!s.worker || s.pending || now - s.lastCapture < INTERVAL || video.readyState < 2 || mediaTime === s.lastVideoTime || !s.basis) return;
    const nativeW = video.videoWidth, nativeH = video.videoHeight;
    if (!nativeW || !nativeH) return;
    const scale = Math.min(1, 640 / Math.max(nativeW, nativeH));
    const sw = Math.max(1, Math.round(nativeW * scale)), sh = Math.max(1, Math.round(nativeH * scale));
    const image = s.buffers.find(buffer => buffer !== s.matched?.image);
    resize(image, sw, sh);
    image.getContext("2d", {alpha:false}).drawImage(video, 0, 0, sw, sh);
    const greyScale = Math.min(1, 160 / Math.max(sw, sh)), w = Math.max(1, Math.round(sw * greyScale)), h = Math.max(1, Math.round(sh * greyScale));
    resize(s.greyCanvas, w, h);
    const g = s.greyCanvas.getContext("2d", {willReadFrequently:true});
    g.drawImage(image, 0, 0, w, h);
    const rgba = g.getImageData(0, 0, w, h).data, grey = new Uint8Array(w * h);
    for (let i = 0, j = 0; i < grey.length; i++, j += 4) grey[i] = (rgba[j]*77 + rgba[j+1]*150 + rgba[j+2]*29) >> 8;
    const id = ++sequence, angle = screenAngle();
    // Exposure time is optional on local camera tracks. Presentation time is the
    // next closest observable timestamp; older browsers use capture at this tick.
    const stamp = [metadata?.captureTime, metadata?.presentationTime, now]
      .find(t => Number.isFinite(t) && t <= now + 5 && t >= now - MAX_AGE);
    const basis = C.basisAt(s.samples, stamp, angle);
    if (!basis) return;
    // Respect an actual exposure timestamp. On presentation-only tracks
    // let the image evidence choose between recent measured attitudes.
    const candidates = stamp === metadata?.captureTime ? undefined :
      [0,20,40,60,80,100].map(ms => C.basisAt(s.samples,stamp-ms,angle));
    const frame = {id, time:stamp, w, h, grey, basis, candidates, optics:C.optics(w,h),
      heightMetres:s.trackingHeight, motion:motionAt(s,stamp)};
    s.pending = {id, time:stamp, image, basis, candidates, w:sw, h:sh, angle,
      ambient:C.sampleAmbient(rgba,w,h)};
    s.lastCapture = now; s.lastVideoTime = mediaTime;
    s.worker.postMessage({kind:"frame", frame}, [grey.buffer]);
  }
  function observeVideo(s) {
    if (typeof video.requestVideoFrameCallback !== "function") return;
    function frameReady(now, metadata) {
      if (session !== s || phase !== "on") return;
      s.lastVideoCallback = now;
      try { capture(s, now, metadata); }
      catch (_) { stop("Lecture des images de la caméra indisponible."); return; }
      s.videoCallback = video.requestVideoFrameCallback(frameReady);
    }
    s.videoCallback = video.requestVideoFrameCallback(frameReady);
  }
  function tryPlace(s, m, x, y) {
    const anchor = C.place(m.basis, m.pose, m.crop, x, y);
    if (!anchor) { status("Vise un sol dégagé à moins de 4 m."); return false; }
    s.anchor = anchor; s.target = null; s.lastPose = m.pose;
    requiresTap = false;
    s.worker.postMessage({kind:"pin", id:m.id, anchor});
    notify(s, "Jade est placée."); return true;
  }
  function reposition(s, x, y) {
    if (session !== s) return;
    const fresh = s.displayed && performance.now() - s.displayed.time <= MAX_AGE;
    if (fresh && s.worker && s.trackingHeight === Number(height.value)) {
      if (!tryPlace(s, s.displayed, x, y)) notify(s, "Vise un sol dégagé à moins de 4 m.");
      else s.lastDraw = undefined; // Show a deliberate tap on the very next frame.
      return;
    }
    // Only a deliberate touch or Replacer may seed a new reference after loss.
    // The old anchor remains visible until a textured floor supports the new one.
    s.target = {x,y}; s.trackingHeight = Number(height.value); s.newOrigin = true;
    try { createWorker(s); notify(s, "Vise un sol texturé pour placer Jade."); }
    catch (_) { trackingFailure(s); }
  }
  function draw(s, now) {
    const rect = canvas.getBoundingClientRect();
    const scale = Math.min(window.devicePixelRatio || 1, 1.5,
      (lightGraphics ? 720 : 960) / Math.max(1, rect.width, rect.height));
    const width = Math.max(1, Math.round(rect.width * scale)), heightPx = Math.max(1, Math.round(rect.height * scale));
    const resized = resize(canvas, width, heightPx);
    const m = s.matched;
    const angle = screenAngle();
    if (s.samples.length && angle !== s.angle) {
      s.basis = C.basis(...s.samples.at(-1).angles, angle); s.angle = angle;
    }
    const tracked = m && now - m.time <= (m.waitingForPixels ? VIDEO_GRACE : MAX_AGE) && m.angle === angle;
    let basis = s.basis, pose = s.lastPose, optics = C.crop(video.videoWidth, video.videoHeight, width, heightPx);
    if (tracked) {
      optics = C.crop(m.w, m.h, width, heightPx); basis = m.basis;
      if (optics && (resized || s.drawnId !== m.id)) {
        ctx.drawImage(m.image, optics.sx, optics.sy, optics.sw, optics.sh, 0, 0, width, heightPx);
        s.drawnId = m.id;
      }
      s.displayed = {...m, crop:optics};
      if (s.target && tryPlace(s, s.displayed, s.target.x, s.target.y)) s.newOrigin = false;
      if (!s.newOrigin) { pose = m.pose; s.lastPose = pose; }
    } else {
      // Show live camera on loss. Keep the last measured translation and rotate
      // the view with the phone. No inertial translation and no camera-facing yaw.
      if (s.drawnId !== null) ctx.clearRect(0,0,width,heightPx);
      s.drawnId = null; s.displayed = null;
    }
    s.tracking = Boolean(tracked && !s.newOrigin);
    if (!s.anchor || !pose || !basis || !optics) {
      setVisible(false);
      if (now >= s.noticeUntil && !(s.target && tracked)) status(s.target ? "Vise un sol texturé pour placer Jade." : "Touche le sol pour placer Jade.");
      return;
    }
    const state = window.JadeAvatar?.arMotionState || {clip:"Idle"};
    s.view.setAvatarState(state);
    const inFrame = s.view.render({basis, pose, optics, anchor:s.anchor, width, height:heightPx, time:now,
      tracking:s.tracking, ambient:s.tracking ? m.ambient : null});
    setVisible(inFrame);
    if (inFrame) window.JadeAvatar?.arFrameRendered?.(state.sequence);
    if (now < s.noticeUntil) return;
    if (!s.tracking || !inFrame) {
      s.lastDiagnostic = -Infinity;
      status(!s.tracking ? "Suivi limité · vise à nouveau le sol." : "Hors champ · vise son emplacement.");
    } else if (now - s.lastDiagnostic >= 500) {
      s.lastDiagnostic = now;
      const distance = Math.hypot(pose.x - s.anchor.x, pose.z - s.anchor.z);
      const metres = distance.toFixed(1).replace(".", ",");
      status("Jade · ≈ " + metres + " m · " + m.inliers + " repères");
    }
  }
  function tick(s, now) {
    if (session !== s || phase !== "on") return;
    if (!eligible()) { stop(); return; }
    try {
      if (s.pending && now - s.pending.time > 5000) { trackingFailure(s); if (session !== s) return; }
      if (!s.basis && now - s.started > 5000) { stop("Capteurs d’orientation indisponibles sur ce navigateur."); return; }
      if (now - s.lastVideoCallback > 250) capture(s,now);
      // Camera timestamps and inertial samples are independent of display FPS.
      if (s.lastDraw === undefined || now - s.lastDraw >= frameMs - 1) {
        s.lastDraw = now;
        draw(s,now);
      }
    } catch (_) { stop("Rendu AR indisponible. Retour à la chambre."); return; }
    s.raf = requestAnimationFrame(t => tick(s,t));
  }
  async function start() {
    if (phase !== "off" || !eligible()) return;
    const error = document.getElementById("ar-lite-error"); if (error) error.hidden = true;
    if (!supported()) { stop("AR Lite nécessite une caméra et des capteurs dans un contexte HTTPS."); return; }
    const s = {controller:new AbortController(), stream:null, worker:null, view:null, layer:null, raf:null, timeout:null,
      orientation:null, basis:null, samples:[], onMotion:null, motion:[], lastVideoCallback:-Infinity, videoCallback:null, target:requiresTap ? null : {x:.5,y:.5}, trackingHeight:Number(height.value),
      anchor:null, lastPose:null, newOrigin:false, tracking:false, drawnId:null, lastDiagnostic:-Infinity, noticeUntil:0,
      buffers:[document.createElement("canvas"), document.createElement("canvas")], greyCanvas:document.createElement("canvas")};
    session = s; change("starting");
    let failure = "Caméra arrière ou capteurs indisponibles/refusés.";
    try {
      const permission = typeof window.DeviceOrientationEvent.requestPermission === "function" ?
        window.DeviceOrientationEvent.requestPermission() : Promise.resolve("granted");
      const media = navigator.mediaDevices.getUserMedia({audio:false, video:{facingMode:{exact:"environment"}, width:{ideal:1280}, height:{ideal:720}}})
        .then(stream => { if (session !== s) { stopTracks(stream); return null; } s.stream = stream; return stream; });
      const [allowed, stream] = await Promise.all([permission, media]);
      if (session !== s) return;
      if (allowed !== "granted" || !stream) { stop("Permission d’orientation refusée."); return; }
      s.orientation = event => {
        if (session !== s) return;
        const angle = screenAngle(), angles = [event.alpha,event.beta,event.gamma];
        const basis = C.basis(...angles,angle);
        if (basis) {
          const time = sensorTime(event);
          if (s.samples.length && time < s.samples.at(-1).time) return;
          s.samples.push({angles, time});
          if (s.samples.length>48) s.samples.shift();
          s.basis = basis; s.angle = angle;
        }
      };
      window.addEventListener("deviceorientation", s.orientation, {passive:true});
      // Optional, local metric cross-check. Keep visual odometry available
      // if the browser supplies neither linear acceleration nor gravity.
      if (window.DeviceMotionEvent) {
        s.onMotion = event => recordMotion(s, event);
        window.addEventListener("devicemotion", s.onMotion, {passive:true});
      }
      for (const track of stream.getVideoTracks()) track.addEventListener("ended", () => { if (session === s) stop("Caméra interrompue."); }, {once:true});
      video.srcObject = stream;
      s.timeout = setTimeout(() => { if (session === s) stop("Ouverture caméra trop lente."); }, 8000);
      await video.play();
      if (session !== s) return;
      clearTimeout(s.timeout); s.timeout = null;
      failure = "Impossible de charger le modèle 3D de Jade. Vérifie la connexion et le rendu WebGL du téléphone.";
      const {createARView} = await import("/assets/ar-lite-renderer.js");
      if (session !== s) return;
      s.layer = document.createElement("canvas"); s.layer.className = "ar-lite-model-layer";
      s.layer.setAttribute("aria-hidden", "true"); canvas.after(s.layer);
      s.view = createARView(s.layer, {onContextLost:() => { if (session === s) stop("Rendu 3D interrompu. Réactive AR pour retrouver Jade."); }});
      await s.view.load({url:canvas.dataset.modelUrl, signal:s.controller.signal});
      if (session !== s) return;
      failure = "Suivi du sol indisponible. Retour à la chambre.";
      createWorker(s); s.started = performance.now(); change("on");
      status(s.target ? "Vise un sol texturé pour placer Jade." : "Touche le sol pour placer Jade.");
      observeVideo(s); s.raf = requestAnimationFrame(t => tick(s,t));
    } catch (_) { if (session === s) stop(failure); }
  }
  button.addEventListener("click", () => phase === "off" ? void start() : stop());
  replace.addEventListener("click", () => { if (session && phase === "on") reposition(session,.5,.5); });
  height.addEventListener("change", () => {
    heightValue.textContent = Number(height.value).toFixed(2) + " m";
    if (session && phase === "on") {
      if (!session.anchor && session.target) reposition(session,session.target.x,session.target.y);
      else notify(session, "Hauteur réglée pour le prochain placement.");
    }
  });
  canvas.addEventListener("pointerdown", event => {
    if (!session || phase !== "on" || event.isPrimary === false || event.button !== 0) { tap = null; return; }
    tap = {session, id:event.pointerId, x:event.clientX, y:event.clientY, time:performance.now()};
  });
  canvas.addEventListener("pointermove", event => {
    if (tap?.id === event.pointerId && Math.hypot(event.clientX-tap.x,event.clientY-tap.y)>12) tap = null;
  });
  canvas.addEventListener("pointercancel", () => { tap = null; });
  canvas.addEventListener("pointerup", event => {
    const start = tap; tap = null;
    if (!start || start.session !== session || phase !== "on" || start.id !== event.pointerId || event.isPrimary === false ||
        performance.now()-start.time > 500 || Math.hypot(event.clientX-start.x,event.clientY-start.y)>12) return;
    const rect = canvas.getBoundingClientRect();
    if (!(rect.width>0 && rect.height>0)) return;
    const x = (event.clientX-rect.left)/rect.width, y = (event.clientY-rect.top)/rect.height;
    if (x>=0 && x<=1 && y>=0 && y<=1) reposition(session,x,y);
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  window.addEventListener("pagehide", () => stop());
  window.JadeARLite = Object.freeze({stop, get active(){return phase === "on";}, get phase(){return phase;}, get visible(){return visible;},
    get placement(){
      const s = session;
      return s?.anchor && s.lastPose ? {anchor:{...s.anchor}, pose:{...s.lastPose}, tracking:s.tracking,
        source:s.tracking ? s.displayed?.source : null, width:canvas.width, height:canvas.height} : null;
    }});
  button.disabled = !supported();
  if (button.disabled) button.title = "AR Lite indisponible sur ce navigateur";
})();
