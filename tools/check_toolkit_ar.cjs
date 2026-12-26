// Compare the synthetic AR Lite cameras only. No tracker, sensor or browser is started.
"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const root = process.argv[2];
if (!root) throw new Error("Run tools/check_toolkit.py");

const nativeFloor = require("../tests/fixtures/ar-lite-camera.js")();
const sharedFloor = require(path.join(root, "synthetic-floor-camera.cjs"))();
for (const args of [[0], [35], [50, true], [20, false, 1.5, 50], [-90, false, 2, 70]]) {
    assert.deepEqual(sharedFloor.frame(...args), nativeFloor.frame(...args));
}

const native = require("../tests/fixtures/ar-lite-room.js");
const shared = require(path.join(root, "synthetic-room.cjs"));
for (const options of [{}, {width: 48, height: 64, table: true, contrast: 0.3, noise: 3}]) {
    const a = native.room(options);
    const b = shared.room(options);
    for (const key of ["width", "height", "tx", "ty"]) assert.equal(b[key], a[key]);
    for (let i = 0; i < 5; i++) {
        const pose = native.orbit(i * 30, 1.4, 55);
        assert.deepEqual(shared.orbit(i * 30, 1.4, 55), pose);
        assert.deepEqual(b.exposure(pose, i), a.exposure(pose, i));
    }
}
console.log("AR Lite parity: 5 floor frames and 10 room exposures with matching poses");
