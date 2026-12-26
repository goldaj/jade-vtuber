/* Own every resource of one Live2D load, including partially failed loads.
 * The caller must dispose the returned lease before loading another model. */
"use strict";
(() => {
  let occupied = false;
  let loading = false;
  let cleanupFailure = null;

  function localAsset(path, manifest) {
    if (typeof path !== "string" || !path) throw new Error("Invalid model asset");
    const url = new URL(path, manifest);
    const folder = new URL(".", manifest);
    if (url.origin !== folder.origin || !url.pathname.startsWith(folder.pathname) ||
        url.search || url.hash || url.username || url.password)
      throw new Error("Model asset outside its folder");
    return url.href;
  }

  async function jointAssets() {
    // All assets are local, public and tied to the exact topology of the export.
    // Decode alongside the original atlases, with no change to voice startup.
    const options = {mode:"same-origin", credentials:"omit", signal:window.AbortSignal?.timeout?.(6000)};
    const [json, png] = await Promise.all(["/assets/r21-joints.json", "/assets/r21-hands.png"].map(
      path => fetch(path, options)));
    if (!json.ok || !png.ok) return null;
    const data = await json.json(), image = new Image();
    const url = URL.createObjectURL(await png.blob());
    try {
      image.src = url;
      await image.decode();
      return data.atlas[0]===image.naturalWidth && data.atlas[1]===image.naturalHeight ? {data,image} : null;
    } finally { URL.revokeObjectURL(url); }
  }

  function guardCoreConstruction(PIXI, settings) {
    const runtime = PIXI.live2d.Live2DFactory?.findRuntime?.(settings);
    if (!runtime?.createInternalModel) return () => {};
    const original = runtime.createInternalModel;
    // Adapter 0.4.0 otherwise loses a newly allocated Core if its internal
    // model constructor throws. The single-load lease bounds this guard.
    const guarded = function(core, ...args) {
      try { return original.call(this, core, ...args); }
      catch (error) {
        const moc = core.__moc;
        const errors = [];
        try { core.release?.(); } catch (failure) { errors.push(failure); }
        try { moc?.release?.(); } catch (failure) { errors.push(failure); }
        if (errors.length) {
          const failure = new Error("Failed model Core could not be released");
          failure.cleanupFailed = true;
          throw failure;
        }
        throw error;
      }
    };
    runtime.createInternalModel = guarded;
    return () => {
      if (runtime.createInternalModel === guarded) runtime.createInternalModel = original;
    };
  }

  async function readManifest(manifest, retry) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 30000);
    try {
      let response;
      try {
        response = await fetch(manifest.href, {
          mode:"same-origin", credentials:"omit", cache:"no-store", signal:controller.signal
        });
      } catch (error) {
        if (!retry || (error.name !== "AbortError" && error.name !== "TypeError")) throw error;
      }
      if (response?.ok) return await response.json();
      if (!retry || (response && ![502, 503, 504].includes(response.status)))
        throw new Error("Model manifest unavailable");
    } finally { clearTimeout(timeout); }
    await new Promise(resolve => setTimeout(resolve, 250));
    return readManifest(manifest, false);
  }

  async function loadOnce(profile, attempt) {
    if (occupied) throw cleanupFailure || new Error("Dispose the previous model before loading another");
    const PIXI = window.PIXI;
    if (!PIXI?.live2d?.Live2DModel?.fromSync || !PIXI.Texture?.from)
      throw new Error("Live2D loader unavailable");
    occupied = true;
    let candidate = null, disposed = false;
    const textures = new Set();
    const dispose = () => {
      if (disposed) return;
      const errors = [];
      const attempt = action => { try { action(); } catch (error) { errors.push(error); } };
      if (candidate) {
        for (const texture of candidate.textures || []) textures.add(texture);
        attempt(() => { candidate.autoUpdate = false; });
        attempt(() => candidate.parent?.removeChild(candidate));
        if (candidate.internalModel) {
          // The lease releases textures separately, exactly once. The SDK
          // destroys motion/expression managers, Core, MOC and renderer here.
          attempt(() => candidate.destroy({children:true}));
        } else {
          // SDK destroy() assumes internalModel exists even after an early
          // failure. Still notify XHR listeners and destroy its container.
          attempt(() => candidate.emit?.("destroy"));
          attempt(() => candidate.unregisterInteraction?.());
          attempt(() => PIXI.Container.prototype.destroy.call(candidate, {children:true}));
        }
        candidate = null;
      }
      for (const texture of textures) {
        if (texture?.baseTexture) attempt(() => texture.destroy(true));
      }
      textures.clear();
      disposed = true;
      if (errors.length) {
        // Never permit a second allocation if release was not confirmed.
        const error = new Error("Model resources could not be released");
        error.cleanupFailed = true;
        cleanupFailure = error;
        throw error;
      }
      occupied = false;
    };
    try {
      const manifest = new URL(profile.manifestUrl, window.location.href);
      if (manifest.origin !== window.location.origin) throw new Error("Non-local model");
      const settings = await readManifest(manifest, profile.id === "next");
      const refs = settings?.FileReferences;
      if (settings?.Version !== 3 || !refs || !Array.isArray(refs.Textures) ||
          !refs.Textures.length || refs.Textures.length > 64)
        throw new Error("Invalid model manifest");
      localAsset(refs.Moc, manifest);
      for (const key of ["Physics", "Pose", "DisplayInfo", "UserData"])
        if (refs[key]) localAsset(refs[key], manifest);
      for (const expression of refs.Expressions || []) localAsset(expression.File, manifest);
      for (const motions of Object.values(refs.Motions || {})) {
        for (const motion of motions) {
          localAsset(motion.File, manifest);
          if (motion.Sound) localAsset(motion.Sound, manifest);
        }
      }
      settings.url = manifest.href;
      const supplemental = profile.id==="next" && window.ArticulatedMotion
        ? jointAssets().catch(() => null) : null;
      const hair = profile.id==="next" && window.StrandMotion
        ? fetch("/assets/r21-hair.json", {mode:"same-origin", credentials:"omit",
            signal:window.AbortSignal?.timeout?.(6000)})
            .then(r=>r.ok ? r.json() : null).catch(()=>null) : null;
      // Own textures before handing the model to the SDK. On r21 the large
      // atlases must not compete for bandwidth or the gateway's connections.
      const loadTexture = path => {
        try {
          const texture = PIXI.Texture.from(localAsset(path, manifest), {
            resourceOptions:{autoLoad:false, crossorigin:"anonymous"}
          });
          textures.add(texture);
          return texture.baseTexture.valid ? Promise.resolve(texture)
            : Promise.resolve(texture.baseTexture.resource.load()).then(() => texture);
        } catch (error) { return Promise.reject(error); }
      };
      try {
        if (profile.id === "next") {
          for (const path of refs.Textures) await loadTexture(path);
        } else {
          const loaded = await Promise.allSettled(refs.Textures.map(loadTexture));
          const failure = loaded.find(result => result.status === "rejected");
          if (failure) throw failure.reason;
        }
      } catch (error) {
        attempt.retryable = true;
        throw error;
      }
      const restoreRuntime = guardCoreConstruction(PIXI, settings);
      try {
        await new Promise((resolve, reject) => {
          candidate = PIXI.live2d.Live2DModel.fromSync(settings, {
            autoUpdate:false, autoInteract:false, motionPreload:"NONE",
            onLoad:resolve, onError:reject
          });
        });
      } catch (error) {
        // The adapter uses XHR for the MOC and auxiliary JSON. Retry network
        // failures, not corrupt models or incompatible Core construction.
        attempt.retryable = ["NetworkError", "AbortError", "TimeoutError"].includes(error?.name) ||
          [0, 502, 503, 504].includes(error?.status) ||
          /network error|failed to fetch|failed to load|load error|http (502|503|504)/i.test(error?.message || "");
        throw error;
      } finally { restoreRuntime(); }
      const mocSha = refs.Moc.match(/(?:^|\/)public-v1\/([a-f0-9]{64})\/[^/]+\.moc3$/)?.[1];
      const assets = await supplemental;
      let joints = null;
      if (assets && mocSha && assets.data.export === mocSha) {
        const texture = new PIXI.Texture(new PIXI.BaseTexture(ArticulatedMotion.skinAtlas(assets.data, assets.image)));
        textures.add(texture);
        if (texture.valid) joints = {data:assets.data, atlas:candidate.textures.push(texture)-1};
      }
      const strands = await hair;
      return Object.freeze({model:candidate, dispose, mocSha, joints,
        hair: mocSha && strands?.export === mocSha ? strands : null});
    } catch (error) {
      dispose();
      if (error?.cleanupFailed) {
        occupied = true;
        cleanupFailure = error;
      }
      throw error;
    }
  }
  async function load(profile) {
    if (occupied || loading)
      throw cleanupFailure || new Error("Dispose the previous model before loading another");
    loading = true;
    try {
      const attempt = {retryable:false};
      try { return await loadOnce(profile, attempt); }
      catch (error) {
        // loadOnce disposes every acquired resource before returning an error.
        // Keep the exclusive load reservation throughout the retry delay.
        if (profile.id !== "next" || !attempt.retryable || occupied || error?.cleanupFailed)
          throw error;
        await new Promise(resolve => setTimeout(resolve, 500));
        return await loadOnce(profile, {retryable:false});
      }
    } finally { loading = false; }
  }
  window.JadeAvatarModelLoader = Object.freeze({load});
})();
