import {
  Box3, Frustum, Group, Matrix4, Mesh, PerspectiveCamera, PlaneGeometry, Scene,
  ShaderMaterial, SRGBColorSpace, Vector3, WebGLRenderer,
  LoadingManager,
} from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { applyMatchedCamera, applyPlacement } from "./projection.js";
import { createJadeARAnimation } from "./ar-lite-animation.js";
import { studyTurn } from "./study-turn.js";
import { paintResponse, roomResponse } from "./ar-lite-room.js";
import { paintPortrait } from "./portrait-brush.js";
import { applyPaintedEdges, tunePaint } from "./painted-edges.js";

const HEIGHT_M = 1.30;
const DEFAULT_FPS = 30;
const MAX_DRAWING_EDGE = 960;
const MAX_TEXTURE_EDGE = 2048;

function resources(root) {
  const geometries = new Set();
  const materials = new Set();
  const skeletons = new Set();
  const textures = new Set();
  root.traverse(node => {
    if (node.geometry) geometries.add(node.geometry);
    if (node.skeleton) skeletons.add(node.skeleton);
    if (node.material) {
      for (const material of Array.isArray(node.material) ? node.material : [node.material]) {
        materials.add(material);
        for (const value of Object.values(material)) {
          if (value?.isTexture) textures.add(value);
        }
      }
    }
  });
  return { geometries, materials, skeletons, textures };
}

function release(root) {
  const {geometries, materials, skeletons, textures} = resources(root);
  const images = new Set([...textures].map(texture => texture.image));
  for (const resource of [...geometries, ...materials, ...skeletons, ...textures]) resource.dispose();
  for (const image of images) image?.close?.();
}

async function boundTextures(root, maxEdge, signal) {
  const sources = [...new Set([...resources(root).textures].map(texture => texture.source))];
  for (const source of sources) {
    throwIfAborted(signal);
    const image = source.data;
    const scale = maxEdge / Math.max(image.width, image.height);
    if (!(scale < 1)) continue;
    const width = Math.max(1, Math.round(image.width * scale));
    const height = Math.max(1, Math.round(image.height * scale));
    source.data = await createImageBitmap(image, {resizeWidth: width, resizeHeight: height, resizeQuality: "high"});
    image.close?.();
  }
}

function contactShadow() {
  const material = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    vertexShader: `varying vec2 point;
      void main() {
        point = uv * 2.0 - 1.0;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`,
    uniforms: {density: {value: 1}},
    fragmentShader: `varying vec2 point;
      uniform float density;
      void main() {
        // Sole extents measured on lowerBody. The floor is local to the pin.
        vec2 floorXZ = point * vec2(.22, -.18);
        float footX = abs(floorXZ.x + .005) - .045;
        vec2 sole = vec2(footX, floorXZ.y - .031) / vec2(.046, .091);
        float contact = 1.0 - smoothstep(.34, 1.0, length(sole));
        float soft = 1.0 - smoothstep(.12, 1.0, length(point - vec2(0.,-.04)));
        float shadow = density * (.185 * soft + .24 * contact);
        gl_FragColor = vec4(0.05, 0.035, 0.045, shadow);
      }`,
  });
  const shadow = new Mesh(new PlaneGeometry(.44, .36), material);
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.y = .001;
  return shadow;
}

function throwIfAborted(signal) {
  if (signal.aborted) throw signal.reason ?? new DOMException("Chargement AR annulé", "AbortError");
}

function localLoader() {
  const manager = new LoadingManager();
  // The shipped GLB is self-contained. Only its embedded texture URLs can be
  // requested by the parser, including after an aborted or failed load.
  manager.setURLModifier(url => {
    if (/^(blob|data):/.test(url)) return url;
    throw new Error("Ressource externe dans le modèle AR");
  });
  return new GLTFLoader(manager);
}

export function createARView(canvas, {onContextLost, studio = false} = {}) {
  const renderer = new WebGLRenderer({canvas, alpha: true, antialias: true, stencil: false});
  renderer.setClearColor(0, 0);
  renderer.outputColorSpace = SRGBColorSpace;
  const scene = new Scene();
  const camera = new PerspectiveCamera(35, 1, .06, 30);
  const world = new Group();
  const visibleBounds = new Box3();
  const worldBounds = new Box3();
  const frustum = new Frustum();
  const clipSpace = new Matrix4();
  const internalAbort = new AbortController();
  scene.add(world);
  const shadow = contactShadow();
  world.add(shadow);
  const attention = studio ? null : roomResponse();
  let tint = null;

  let animation = null, turnHead = null;
  const draw = () => renderer.render(scene, camera);
  let latestState;
  let disposed = false;
  let started = false;
  let fps = DEFAULT_FPS;
  // Only the standalone desktop viewer requests a larger drawing buffer.
  let maxEdge = studio ? 1920 : MAX_DRAWING_EDGE;
  let lastTime = -Infinity;
  let previousPose, previousAnchor, previousTx, previousTy, previousSequence;
  let visible = false;
  canvas.style.visibility = "hidden";

  function contextLost() {
    if (!disposed) onContextLost?.();
  }
  canvas.addEventListener("webglcontextlost", contextLost);

  async function load({url, signal, embedded}) {
    if (started || disposed) throw new Error("Chargement AR déjà terminé ou annulé");
    started = true;
    const relayAbort = () => internalAbort.abort(signal.reason);
    if (signal?.aborted) relayAbort();
    else signal?.addEventListener("abort", relayAbort, {once: true});
    const loadSignal = internalAbort.signal;
    let imported;
    try {
      let bytes;
      if (studio && embedded instanceof ArrayBuffer) {
        bytes = embedded;
      } else {
        const modelUrl = new URL(url, canvas.ownerDocument.baseURI);
        if (modelUrl.origin !== canvas.ownerDocument.location.origin) throw new Error("Origine du modèle AR invalide");
        const response = await fetch(modelUrl, {credentials: "same-origin", redirect: "error", signal: loadSignal});
        if (!response.ok) throw new Error(`Modèle AR indisponible (${response.status})`);
        bytes = await response.arrayBuffer();
      }
      throwIfAborted(loadSignal);
      const gltf = await localLoader().parseAsync(bytes, "");
      imported = gltf.scene;
      throwIfAborted(loadSignal);
      if (!gltf.animations.some(clip => clip.name === "Idle")) throw new Error("Boucle Idle absente du modèle AR");
      await boundTextures(imported, Math.min(MAX_TEXTURE_EDGE, renderer.capabilities.maxTextureSize), loadSignal);
      throwIfAborted(loadSignal);

      applyPaintedEdges(imported);
      paintPortrait(imported);
      const paint = resources(imported).materials;
      tunePaint(paint, renderer.capabilities.getMaxAnisotropy());
      if (!studio) tint = paintResponse(paint);
      imported.updateMatrixWorld(true);
      const bounds = new Box3().setFromObject(imported, true);
      const height = bounds.getSize(new Vector3()).y;
      if (!(Number.isFinite(height) && height > 0)) throw new Error("Dimensions du modèle AR invalides");
      animation = createJadeARAnimation(imported, gltf.animations, gltf.parser.json.animations);
      animation.setState(latestState);
      if (studio) turnHead = studyTurn(imported.getObjectByName("head"));

      // Separate camera, anchor and animation. Only this wrapper is scaled to
      // metres, so the model's rest sole is on the physical floor at y = 0.
      const fit = new Group();
      const scale = HEIGHT_M / height;
      fit.scale.setScalar(scale);
      fit.position.y = -bounds.min.y * scale;
      fit.updateMatrix();
      visibleBounds.copy(bounds).expandByScalar(.04).applyMatrix4(fit.matrix);
      fit.add(imported);
      world.add(fit);
      imported = null;
      return gltf.parser.json.animations.map(({name, extras}) => ({name, heldFace: extras?.heldFace}));
    } finally {
      signal?.removeEventListener("abort", relayAbort);
      if (imported) release(imported);
    }
  }

  function clear() {
    if (disposed || !visible) return;
    renderer.clear();
    visible = false;
    lastTime = -Infinity;
    canvas.style.visibility = "hidden";
  }

  function render({basis, pose, optics, anchor, width, height, time, studyYaw = 0, tracking = false, ambient}) {
    if (disposed || !animation || !basis || !pose || !optics || !anchor || !(width > 0 && height > 0)) {
      clear();
      return false;
    }
    const scale = Math.min(1, maxEdge / Math.max(width, height));
    const w = Math.max(1, Math.round(width * scale));
    const h = Math.max(1, Math.round(height * scale));
    const resized = canvas.width !== w || canvas.height !== h;
    // A matched video frame always comes with a new pose. Repaint it at once,
    // but keep the cap when only live orientation changes during tracking loss.
    const matchedFrameChanged = pose !== previousPose || anchor !== previousAnchor ||
      optics.tx !== previousTx || optics.ty !== previousTy || latestState?.sequence !== previousSequence;
    if (!studio && !resized && !matchedFrameChanged && time - lastTime < 1000 / fps - 1) return visible;
    if (resized) renderer.setSize(w, h, false);

    applyMatchedCamera(camera, basis, pose, optics);
    applyPlacement(world, anchor);
    world.updateMatrixWorld();
    frustum.setFromProjectionMatrix(clipSpace.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    worldBounds.copy(visibleBounds).applyMatrix4(world.matrixWorld);
    previousPose = pose;
    previousAnchor = anchor;
    previousTx = optics.tx;
    previousTy = optics.ty;
    previousSequence = latestState?.sequence;
    if (!frustum.intersectsBox(worldBounds)) {
      clear();
      lastTime = time;
      return false;
    }

    const cue = attention?.({time, pose, anchor, ambient, tracking, speaking:latestState?.speaking});
    if (cue) {
      tint(cue);
      shadow.material.uniforms.density.value = .65 + .35 * cue.light;
    }
    animation.update(time, cue);
    if (turnHead) turnHead(studyYaw, draw);
    else draw();
    lastTime = time;
    visible = renderer.info.render.triangles > 2;
    if (visible) latestState?.voluntary?.applied?.();
    canvas.style.visibility = visible ? "visible" : "hidden";
    return visible;
  }

  function dispose() {
    if (disposed) return;
    clear();
    disposed = true;
    internalAbort.abort();
    canvas.removeEventListener("webglcontextlost", contextLost);
    animation?.dispose();
    animation = null;
    turnHead = null;
    tint = null;
    latestState = null;
    release(scene);
    scene.clear();
    world.clear();
    renderer.dispose();
    renderer.forceContextLoss();
  }

  return {
    load, render, clear, dispose,
    setAvatarState(state) {
      if (disposed) return;
      latestState = state;
      animation?.setState(state);
    },
    setPerformance(options) {
      if (Number.isFinite(options.fps)) fps = Math.max(15, Math.min(DEFAULT_FPS, options.fps));
      if (Number.isFinite(options.maxLongEdge)) maxEdge = Math.max(320, Math.min(MAX_DRAWING_EDGE, options.maxLongEdge));
    },
  };
}
