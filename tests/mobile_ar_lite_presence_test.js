/* A fixed point and a changing pose. The tracker sees real pixels from a
 * synthetic room, no path, world position, depth buffer or scene geometry. */
"use strict";
const assert = require("node:assert/strict");
const C = require("../src/jade_runtime/mobile_web/ar-lite-core.js");
const { room, orbit } = require("./fixtures/ar-lite-room.js");

// Optional offline comparison with Android. Export the exact synthetic exposures
// without writing anything during normal browser tests. No device is involved.
function replayWriter(path) {
    const fs = require("node:fs");
    const file = fs.openSync(path, "wx");
    const number = value => {
        const word = Buffer.alloc(4);
        word.writeInt32BE(value);
        fs.writeSync(file, word);
    };
    const values = (...items) => {
        const row = Buffer.alloc(8 * items.length);
        items.forEach((v, i) => row.writeDoubleBE(v, i * 8));
        fs.writeSync(file, row);
    };
    const basis = b => values(...b.right, ...b.up, ...b.back);
    return {
        start(name, count) {
            number(count);
            number(Buffer.byteLength(name));
            fs.writeSync(file, name);
        },
        exposure(frame, p, initial) {
            number(frame.time);
            number(frame.w);
            number(frame.h);
            values(frame.optics.tx, frame.optics.ty);
            const candidates = frame.candidates || [frame.basis];
            number(candidates.length);
            candidates.forEach(basis);
            fs.writeSync(file, frame.grey);
            // Ground truth follows the input. The estimator never reads it.
            values(p.x - initial.x, p.height, p.z - initial.z, -initial.x, -initial.z);
            basis(C.basis(p.yaw, p.tilt, 0));
        },
        close() {
            number(-1);
            fs.closeSync(file);
        },
    };
}
const replay = process.argv[2] === "--android-replay" ? replayWriter(process.argv[3]) : null;

function exposure(scene, p, i) {
    return {
        w: scene.width,
        h: scene.height,
        basis: C.basis(p.yaw, p.tilt, 0),
        id: i + 1,
        time: i * 100,
        optics: C.optics(scene.width, scene.height),
        heightMetres: 1.25,
        grey: scene.exposure(p, i),
    };
}
function follow(name, next, options = {}, adjust = () => {}, length = 96) {
    const scene = room(options),
        tracker = C.makeTracker(),
        initial = next(0);
    let anchor,
        peak = 0,
        floorError = 0,
        lastError = 0,
        offFloor = 0,
        nearest = Infinity;
    const target = { x: -initial.x, z: -initial.z, y: 0 };
    replay?.start(name, length + 1);
    for (let i = 0; i <= length; i++) {
        const p = next(i);
        const frame = exposure(scene, p, i);
        adjust(frame, i, p);
        replay?.exposure(frame, p, initial);
        const k = tracker.observe(frame);
        assert(k, name + " lost tracking at " + i);
        if (k.source === "scene") offFloor++;
        const truth = { x: p.x - initial.x, height: p.height, z: p.z - initial.z };
        const contact = C.project(C.basis(p.yaw, p.tilt, 0), truth, frame.optics, target);
        if (i === 0) {
            anchor = C.place(frame.basis, k.pose, frame.optics, contact.x, contact.y);
            assert(anchor && Object.isFrozen(anchor) && tracker.pin(frame.id, anchor));
        }
        const basis = frame.candidates?.[k.lag] ?? frame.basis;
        const foot = C.project(basis, k.pose, frame.optics, { ...anchor, y: 0 });
        if (contact && contact.x >= 0 && contact.x <= 1 && contact.y >= 0 && contact.y <= 1) {
            assert(foot, name + " lost the projected feet");
            floorError = Math.max(
                floorError,
                Math.hypot((foot.x - contact.x) * frame.w, (foot.y - contact.y) * frame.h)
            );
        }
        nearest = Math.min(nearest, Math.hypot(k.pose.x - anchor.x, k.pose.z - anchor.z));
        lastError = Math.hypot(k.pose.x - truth.x, k.pose.z - truth.z, k.pose.height - truth.height);
        peak = Math.max(peak, lastError);
        assert(tracker.keyCount <= 24);
    }
    console.log(
        name,
        "max error (m)",
        peak.toFixed(3),
        "end",
        lastError.toFixed(3),
        "contact (px)",
        floorError.toFixed(2),
        "mapped",
        offFloor
    );
    return { peak, floorError, lastError, offFloor, nearest };
}
const ramp = i => 1 - Math.abs(48 - i) / 48;
const near = follow("approach", i => orbit(0, 2.4 - 1.75 * ramp(i), 60 + 28 * ramp(i)));
const masked = follow(
    "concealed floor",
    i => orbit(0, 2.4 - 1.6 * ramp(i), 60 + 33 * ramp(i)),
    {},
    (frame, i) => {
        if (i > 20 && i < 76) frame.grey.fill(123, Math.floor(frame.grey.length * 0.77));
    }
);
const swivel = follow("turn in place, then step", i => ({
    ...orbit(0, 1.9 - Math.max(0, i - 60) * 0.035, 65),
    yaw: Math.min(i * 6, 360),
}));
const still = follow(
    "stationary sensor noise",
    () => orbit(0, 1.6, 65),
    {},
    (frame, i) => {
        frame.basis = C.basis(0.18 * Math.sin(i * 0.6), 65 + 0.09 * Math.sin(i * 0.52), 0.12 * Math.sin(i * 0.23));
    },
    600
);
const micro = follow("4 cm sideways and forward, 6 cm lift", i => {
    const t = Math.sin((i * Math.PI) / 48);
    return { ...orbit(0, 1.8 - 0.04 * t, 65, 1.25 + 0.06 * t), x: 0.04 * Math.sin((i * Math.PI) / 24) };
});
assert(micro.peak < 0.019 && Math.abs(micro.nearest - 1.76) < 0.01, "small steps and height changes must register");
const level = follow("level orbit", i => orbit(i * 3.75, 1.2, 61 + Math.min(27, Math.min(i, 96 - i) * 1.5)));
const dim = follow("low contrast", i => orbit(i * 3.75, 1.56, 63), { contrast: 0.12 });
const table = follow("table occluding floor", i => orbit(i * 3.75, 1.75, 64), { table: true });
const mixed = follow("moving height, range and yaw", i =>
    orbit(i * 3.75, 1.7 + 0.42 * Math.cos(i * 0.13), 70 + 6 * Math.sin(i * 0.14), 1.25 + 0.045 * Math.sin(i * 0.42))
);
const high = follow("passing above horizon", i =>
    orbit(i * 3.75, 1.45, 62 + Math.min(41, Math.min(i, 96 - i) * 1.55))
);

assert(near.peak < 0.06 && near.lastError < 0.02 && Math.abs(near.nearest - 0.65) < 0.04);
assert(masked.peak < 0.1 && masked.offFloor > 12, "must use previously triangulated landmarks");
assert(
    swivel.peak < 0.04 && Math.abs(swivel.nearest - 0.64) < 0.035,
    "rotating in place must not mask subsequent steps"
);
assert(still.peak < 0.018, "stationary camera drifted");
for (const view of [near, masked, swivel, still, level, dim, table, mixed]) {
    assert(view.peak < 0.11 && view.lastError < 0.035 && view.floorError < 4);
}
assert(high.peak < 0.16 && high.lastError < 0.03 && high.floorError < 10 && high.offFloor >= 25);

// The attitude sensor is ahead of pictures that have no capture timestamp.
// The tracker must choose between measured orientations, even when the phone
// has just accelerated from rest and when the latency changes during a walk.
function withDelay(path, delay) {
    const position = t => path(Math.max(0, t - 12));
    return [
        position,
        (frame, i) => {
            frame.time = i * 75;
            frame.candidates = [0, 20, 40, 60, 80, 100].map(ms => {
                const p = position(i + (delay(i) - ms) / 75);
                return C.basis(p.yaw, p.tilt, 0);
            });
            frame.basis = frame.candidates[0];
        },
    ];
}
const [turn, pivotDelay] = withDelay(
    i => ({ ...orbit(0, 1.9, 68 + 7 * Math.sin(i * 0.177)), yaw: 30 * Math.sin(i * 0.145) }),
    () => 87
);
const delayedPivot = follow("late video, turn in place", turn, {}, pivotDelay, 193);
assert(delayedPivot.peak < 0.035 && delayedPivot.floorError < 2);
const [walk, walkDelay] = withDelay(
    i =>
        orbit(
            2 * i + 6 * Math.sin(i * 0.22),
            1.6 + 0.37 * Math.cos(i * 0.066),
            68 + 6 * Math.sin(i * 0.115) + 2.5 * Math.sin(i * 0.42),
            1.25 + 0.035 * Math.sin(i * 0.42)
        ),
    i => 58 + 11 * Math.sin(i * 1.72) + 9 * Math.sin(i * 0.52)
);
const delayedOrbit = follow("varying presentation delay", walk, {}, walkDelay, 193);
assert(delayedOrbit.peak < 0.11 && delayedOrbit.floorError < 3);
replay?.close();

// The opposite ordering also occurs: the first report of fresh pixels
// carries the previous attitude and the next report reuses those pixels.
// The camera must recover without a new gesture or a third different image.
for (const late of [2, 10, 26]) {
    const scene = room(),
        tracker = C.makeTracker(),
        radius = 1.65;
    for (let i = 0; i < late; i++) {
        const frame = exposure(scene, orbit(i * 2, radius, 66), i);
        assert(tracker.observe(frame));
        if (i === 0) tracker.pin(frame.id);
    }
    const p = orbit(late * 2, radius, 66),
        frame = exposure(scene, p, late);
    const ahead = tracker.observe({ ...frame, basis: C.basis((late - 1) * 2, 66, 0) });
    if (late === 10) assert(!ahead && tracker.waitingForVideo, "a late attitude implied a sudden reverse step");
    const fixed = tracker.observe({ ...frame, id: frame.id + 1, time: frame.time + 75 });
    assert(fixed, "did not recover from a stale orientation");
    assert(Math.hypot(fixed.pose.x - p.x, fixed.pose.z - p.z + radius, fixed.pose.height - p.height) < 0.025);
}
function scaleTest(useMotion) {
    // A patterned tabletop is only 65 cm below a phone carried at 1.25 m.
    // Synthetic accelerations come from the analytic trajectory. The calibrated
    // height is unchanged and no true position/depth is available to the worker.
    const scene = room({ walls: 12, contrast: 0.68 });
    const tracker = C.makeTracker(),
        omega = (2 * Math.PI) / 2.7;
    const offset = t => [0.235 * Math.sin(omega * t), 0, 0.105 * Math.sin(2 * omega * t)];
    const errors = [];
    for (let i = 0; i < 80; i++) {
        const time = 100 * i,
            [x, , z] = offset(time / 1000);
        const p = { ...orbit(0, 0, 40, 0.65), x, z };
        const frame = exposure(scene, p, i);
        if (useMotion) {
            frame.motion = [];
            for (let ms = Math.max(0, time - 300); ms <= time; ms += 10) {
                const [u, , v] = offset((ms - 5) / 1000);
                frame.motion.push({ time: ms, a: [-omega * omega * u, 0, -4 * omega * omega * v] });
            }
        }
        const result = tracker.observe(frame);
        assert(result, "tabletop sample " + i);
        if (i > 30) errors.push(Math.hypot(result.pose.x - x, result.pose.z - z));
    }
    return errors.reduce((a, b) => a + b) / errors.length;
}
const inertial = scaleTest(true),
    visual = scaleTest(false);
console.log("Tabletop mean error", inertial, "visual only", visual);

assert(visual > 0.09 && inertial < 0.028, "correct the raised surface only with correlated acceleration changes");

const blank = room({ contrast: 0, noise: 0, walls: 25 });
const tracker = C.makeTracker();
const frame = exposure(blank, orbit(0, 0, 45), 1);
frame.grey.fill(125);
frame.motion = [{ time: 95, a: [1, 0, 0] }];
assert.equal(tracker.observe(frame), null, "inertial data cannot initialise an unobservable floor");
assert.equal(tracker.keyCount, 0);

const wrap = C.basisAt(
    [
        { angles: [359, 65, 0], time: 15 },
        { angles: [1, 65, 0], time: 35 },
    ],
    25
);
const dot = (a, b) => a.reduce((n, x, i) => n + x * b[i], 0);
assert(dot(wrap.right, C.basis(0, 65, 0).right) > 0.999999, "orientation must cross north on the short arc");
for (const v of Object.values(wrap)) assert(Math.abs(dot(v, v) - 1) < 1e-10);
assert(Math.abs(dot(wrap.up, wrap.right)) + Math.abs(dot(wrap.back, wrap.up)) < 1e-10);
assert.deepEqual(
    C.basisAt(
        [
            { angles: [358, 65, 0], time: 10 },
            { angles: [1, 65, 0], time: 140 },
        ],
        100,
        90
    ),
    C.basis(1, 65, 0, 90),
    "no interpolation over a timing gap"
);
