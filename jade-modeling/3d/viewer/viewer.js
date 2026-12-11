import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

async function openViewer() {
  const canvas = document.querySelector("canvas");
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xe7e8e1);
  scene.add(new THREE.HemisphereLight(0xfffaf0, 0xd4e3df, 1.85));
  const key = new THREE.DirectionalLight(0xfffaf2, 1.6);
  key.position.set(-2, 4, 3);
  scene.add(key);
  const camera = new THREE.PerspectiveCamera(26, 1, 0.02, 30);
  const orbit = new OrbitControls(camera, canvas);
  orbit.enablePan = false;
  orbit.minDistance = 0.12;
  orbit.maxDistance = 6;

  const gltf = await new GLTFLoader().loadAsync("../model/jade.glb");
  scene.add(gltf.scene);
  const box = new THREE.Box3().setFromObject(gltf.scene, true);
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  const view = document.querySelector("#view");
  const frame = document.querySelector("#frame");
  const clip = document.querySelector("#clip");
  const pause = document.querySelector("#pause");
  function draw() {
    renderer.render(scene, camera);
  }
  orbit.addEventListener("change", draw);
  function setView() {
    const portrait = frame.value === "head";
    orbit.target.set(center.x, box.min.y + size.y * (portrait ? 0.82 : 0.5), center.z);
    const yaw = THREE.MathUtils.degToRad(Number(view.value));
    const halfHeight = Math.max(size.y * (portrait ? 0.21 : 0.55), size.x * (portrait ? 0.42 : 0.55) / camera.aspect);
    const distance = halfHeight / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) + size.z / 2;
    camera.position.copy(orbit.target).add(new THREE.Vector3(Math.sin(yaw) * distance, 0, Math.cos(yaw) * distance));
    orbit.update();
    draw();
  }
  view.addEventListener("change", setView);
  frame.addEventListener("change", setView);
  const resize = new ResizeObserver(() => {
    const { width, height } = canvas.getBoundingClientRect();
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    setView();
  });
  resize.observe(canvas);
  const mixer = new THREE.AnimationMixer(gltf.scene);
  let previous;
  function tick(time) {
    mixer.update(Math.max(0, Math.min(0.1, (time - previous) / 1000)));
    previous = time;
    draw();
  }
  function updatePlayback() {
    previous = performance.now();
    renderer.setAnimationLoop(clip.value !== "" && mixer.timeScale ? tick : null);
    draw();
  }
  gltf.animations.forEach((animation, index) => clip.add(new Option(animation.name, String(index))));
  clip.disabled = !gltf.animations.length;
  clip.addEventListener("change", () => {
    mixer.stopAllAction();
    mixer.timeScale = 1;
    pause.textContent = "Pause";
    pause.disabled = clip.value === "";
    if (clip.value !== "") mixer.clipAction(gltf.animations[Number(clip.value)]).reset().play();
    updatePlayback();
  });
  pause.addEventListener("click", () => {
    mixer.timeScale = mixer.timeScale ? 0 : 1;
    pause.textContent = mixer.timeScale ? "Pause" : "Reprendre";
    updatePlayback();
  });
  setView();
  document.querySelector("#status").textContent = "";
}

openViewer().catch(error => {
  document.querySelector("#status").textContent = "Ouverture impossible. " + error.message;
});
