import assert from "node:assert/strict";
import test from "node:test";
import { createRequire } from "node:module";
import { Group, PerspectiveCamera, Vector3 } from "three";
import { applyMatchedCamera, applyPlacement } from "./projection.js";

const core = createRequire(import.meta.url)("../../../src/jade_runtime/mobile_web/ar-lite-core.js");

test("the WebGL lens agrees with AR Lite after cropping and screen rotation", () => {
  const pose = { x: 0.18, height: 1.25, z: -0.07 };
  for (const screen of [0, 90, 180, 270]) {
    const basis = core.basis(11, 72, -8, screen);
    for (const [w, h] of [[420, 890], [890, 420]]) {
      const crop = core.crop(1280, 720, w, h);
      const camera = new PerspectiveCamera(35, 1, 0.06, 40);
      applyMatchedCamera(camera, basis, pose, crop);
      for (const xyz of [[0, 0, -2], [0.1, 1.30, -2], [-0.29, 0.88, -2.25]]) {
        const [x, y, z] = xyz;
        const expected = core.project(basis, pose, crop, { x, y, z });
        const projected = new Vector3(...xyz).project(camera);
        assert.ok(expected);
        assert.ok(Math.abs((projected.x + 1) / 2 - expected.x) < 1e-8);
        assert.ok(Math.abs((1 - projected.y) / 2 - expected.y) < 1e-8);
      }
    }
  }
});

test("the +Z face points toward the initial camera, feet on the chosen anchor", () => {
  const pose = { x: -0.3, height: 1.25, z: 0.5 };
  const anchor = core.place(core.basis(10, 52, 4), pose, core.crop(720, 1280, 390, 844));
  assert.ok(anchor);
  const group = new Group();
  applyPlacement(group, anchor);
  assert.deepEqual(group.position.toArray(), [anchor.x, 0, anchor.z]);
  const facing = group.getWorldDirection(new Vector3());
  const toCamera = new Vector3(pose.x - anchor.x, 0, pose.z - anchor.z).normalize();
  assert.ok(facing.distanceTo(toCamera) < 1e-8);
});
