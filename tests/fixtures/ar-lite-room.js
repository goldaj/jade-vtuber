/* Raycast a stationary room. The estimator receives luma and orientation only.
 * Deliberately independent of the AR projection code, including its world axes. */
"use strict";
const D = Math.PI / 180;
function grain(x, y, seed) {
    let n = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + seed) | 0;
    n = Math.imul(n ^ (n >>> 13), 1274126177);
    return ((n ^ (n >>> 16)) >>> 24) - 128;
}
function pattern(x, y, seed) {
    const i = Math.floor(x),
        j = Math.floor(y),
        a = x - i,
        b = y - j;
    return (
        (1 - a) * ((1 - b) * grain(i, j, seed) + b * grain(i, j + 1, seed)) +
        a * ((1 - b) * grain(i + 1, j, seed) + b * grain(i + 1, j + 1, seed))
    );
}
function axes(yaw, tilt) {
    const a = yaw * D,
        b = tilt * D,
        c = Math.cos(a),
        s = Math.sin(a),
        t = Math.sin(b),
        d = Math.cos(b);
    return { right: [c, 0, -s], up: [-s * d, t, -c * d], back: [s * t, d, c * t] };
}
function orbit(yaw, radius, tilt, height = 1.25) {
    return { yaw, tilt, x: radius * Math.sin(yaw * D), z: radius * Math.cos(yaw * D), height };
}
function room({
    width = 90,
    height = 160,
    fov = 70,
    contrast = 0.48,
    noise = 1.7,
    walls = 3.0,
    table = false,
} = {}) {
    const ty = Math.tan(0.5 * fov * D),
        tx = (ty * width) / height;
    function exposure(p, id = 0) {
        const { right, up, back } = axes(p.yaw, p.tilt);
        const grey = new Uint8ClampedArray(width * height);
        for (let i = 0, y = 0; y < height; y++) {
            const v = (1 - (2 * (y + 0.5)) / height) * ty;
            for (let x = 0; x < width; x++, i++) {
                const u = ((2 * (x + 0.5)) / width - 1) * tx;
                const dx = right[0] * u + up[0] * v - back[0],
                    dy = up[1] * v - back[1],
                    dz = right[2] * u + up[2] * v - back[2];
                const sx = (Math.sign(dx) * walls - p.x) / dx;
                const sy = ((dy > 0 ? 2.75 : 0) - p.height) / dy;
                const sz = (Math.sign(dz) * walls - p.z) / dz;
                const desk = table && dy < 0 ? (0.76 - p.height) / dy : Infinity;
                const onTable = desk < 4 && Math.abs(p.x + desk * dx) < 1.02 && Math.abs(p.z + desk * dz) < 0.65;
                const dist = Math.min(
                    dx ? sx : Infinity,
                    dy ? sy : Infinity,
                    dz ? sz : Infinity,
                    onTable ? desk : Infinity
                );
                const gx = p.x + dist * dx,
                    gy = p.height + dist * dy,
                    gz = p.z + dist * dz;
                let value;
                if (dist === desk) value = 95 + 0.81 * pattern(gx * 12, gz * 10, 371);
                else if (dist === sy && dy < 0) {
                    value =
                        125 +
                        contrast *
                            (0.65 * pattern(gx * 11, gz * 14, 71) +
                                0.38 * pattern(gx * 3, gz * 2, 192) +
                                0.18 * pattern(gx * 32, gz * 4, 5) +
                                ((gz + 0.05) * 4 - Math.floor((gz + 0.05) * 4) < 0.035 ? -35 : 5));
                } else if (dist === sy) value = 198;
                else {
                    const s = dist === sx ? gz : gx,
                        side = dist === sx ? (dx > 0 ? 1 : 2) : dz > 0 ? 3 : 4;
                    value =
                        gy < 0.09
                            ? 75
                            : 155 +
                              0.61 * pattern(s * 7, gy * 8, side * 718) +
                              0.36 * pattern(s * 3, gy * 3, side * 83);
                }
                grey[i] = value + (noise * grain(i, id, 71)) / 128 + (id % 7);
            }
        }
        return new Uint8Array(grey.buffer);
    }
    return { width, height, exposure, tx, ty };
}
module.exports = { axes, orbit, room };
