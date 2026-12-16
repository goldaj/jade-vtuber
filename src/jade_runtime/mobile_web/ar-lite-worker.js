/* Sparse, rotation-compensated visual odometry. Owned by the AR worker.
 * Positions are metric camera centres, never offsets applied to the anchor. */
"use strict";

const sq = n => n * n;
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const distance = (a, b) => Math.hypot(a.x - b.x, a.height - b.height, a.z - b.z);
const delta = (a, b) => [a.x - b.x, a.height - b.height, a.z - b.z];
const scale = (a, k) => [k * a[0], k * a[1], k * a[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const plus = (p, d) => ({ x: p.x + d[0], height: p.height + d[1], z: p.z + d[2] });
const norm = a => Math.sqrt(dot(a, a));
const ZERO = [0, 0, 0];
const clamp = (x, l, h) => Math.max(l, Math.min(x, h));
const at = (data, w, x, y) => {
  const i = x | 0,
    j = y | 0,
    n = i + j * w,
    a = x - i,
    b = y - j;
  return (data[n] * (1 - a) + data[n + 1] * a) * (1 - b) + (data[n + w] * (1 - a) + data[n + w + 1] * a) * b;
};
function level(data, w, h, half) {
  // All levels use pixel centres. Filtering before decimation also reduces
  // the influence of phone sensor noise on the gradient of a dark floor.
  const nx = half ? w >> 1 : w,
    ny = half ? h >> 1 : h;
  const tmp = new Float32Array(nx * h),
    dst = new Float32Array(nx * ny);
  for (let j = 0; j < h; j++)
    for (let i = 0; i < nx; i++) {
      const k = j * w + (half ? 2 * i : i);
      const left = i ? data[k - 1] : data[k];
      const right = i + 1 < nx ? data[k + (half ? 2 : 1)] : data[k + (half ? 1 : 0)];
      tmp[j * nx + i] = half
        ? (left + right + 3 * (data[k] + data[k + 1])) * 0.125
        : (left + right + 2 * data[k]) * 0.25;
    }
  for (let j = 0; j < ny; j++)
    for (let i = 0; i < nx; i++) {
      const k = (half ? 2 * j : j) * nx + i;
      const up = j ? tmp[k - nx] : tmp[k];
      const down = j + 1 < ny ? tmp[k + (half ? 2 : 1) * nx] : tmp[k + (half ? nx : 0)];
      dst[j * nx + i] = half ? (up + down + 3 * (tmp[k] + tmp[k + nx])) * 0.125 : (up + down + 2 * tmp[k]) * 0.25;
    }
  return { data: dst, w: nx, h: ny };
}
function prepare(frame) {
  const { w, h, grey, optics } = frame;
  const a = level(grey, w, h, false),
    b = level(a.data, w, h, true);
  // The feature map needs pixels, not a sensor history.
  return {
    frame: { ...frame, motion: undefined, candidates: undefined },
    w,
    h,
    fx: (0.5 * w) / optics.tx,
    fy: (0.5 * h) / optics.ty,
    cx: (w - 1) / 2,
    cy: (h - 1) / 2,
    basis: frame.basis,
    levels: [a, b, level(b.data, b.w, b.h, true)],
  };
}
function bearing(view, x, y) {
  const { back, right, up } = view.basis;
  const u = (x - view.cx) / view.fx,
    v = (view.cy - y) / view.fy;
  return [
    right[0] * u + up[0] * v - back[0],
    right[1] * u + up[1] * v - back[1],
    right[2] * u + up[2] * v - back[2],
  ];
}
function corner(a, x, y) {
  let xx = 0,
    yy = 0,
    xy = 0,
    w = a.w,
    d = a.data;
  for (let row = -2; row <= 2; row++)
    for (let col = -2; col <= 2; col++) {
      const k = (y + row) * w + x + col;
      const u = d[k + 1] - d[k - 1],
        v = d[k + w] - d[k - w];
      xx += u * u;
      yy += v * v;
      xy += u * v;
    }
  return (xx + yy - Math.sqrt(sq(xx - yy) + 4 * xy * xy)) / 50;
}
function select(view, pose, retained = []) {
  const nx = Math.round(view.w / 12),
    ny = Math.round(view.h / 12);
  const cells = new Array(nx * ny);
  for (const f of retained) {
    if (f.x < 5 || f.x >= view.w - 5 || f.y < 5 || f.y >= view.h - 5) continue;
    const k = Math.floor((f.x * nx) / view.w) + nx * Math.floor((f.y * ny) / view.h);
    if (!cells[k] || f.age > cells[k].age) cells[k] = f;
  }
  const items = [];
  for (let row = 0; row < ny; row++)
    for (let col = 0; col < nx; col++) {
      const i = col + row * nx;
      if (cells[i]) {
        items.push(cells[i]);
        continue;
      }
      let x,
        y,
        best = 5.5;
      for (
        let j = Math.max(5, Math.round((row * view.h) / ny));
        j < Math.min(view.h - 5, ((row + 1) * view.h) / ny);
        j += 2
      )
        for (
          let l = Math.max(5, Math.round((col * view.w) / nx));
          l < Math.min(view.w - 5, ((col + 1) * view.w) / nx);
          l += 2
        ) {
          const q = corner(view.levels[0], l, j);
          if (q > best) {
            best = q;
            x = l;
            y = j;
          }
        }
      if (x !== undefined) items.push({ x, y, age: 0 });
    }
  for (const f of items) {
    f.ray = bearing(view, f.x, f.y);
    f.ground = f.ray[1] < -0.1 ? -pose.height / f.ray[1] : Infinity;
    f.depth = f.depth || 0;
  }
  return { view, pose, items };
}
// Patch correlation, normalised for exposure changes. A coarse search
// allows larger movements between callbacks on slower phones.
// Local plane homography. Resample the reference patch into the target
// orientation when a gap makes rotation or perspective large.
function planeWarp(old, cur, f, ray) {
  const from = old.basis,
    to = cur.basis;
  const ax = (u, v) => {
    const deriv = add(u, scale(ray, -u[1] / ray[1]));
    const scaleZ = -dot(to.back, ray);
    const du = dot(from.right, deriv) + dot(from.right, f.ray) * dot(from.back, deriv);
    const dv = dot(from.up, deriv) + dot(from.up, f.ray) * dot(from.back, deriv);
    return [(v * du * scaleZ * old.fx) / cur.fx, (-v * dv * scaleZ * old.fy) / cur.fy];
  };
  if (ray[1] > -0.18 || f.ray[1] > -0.18) return null;
  const [a, c] = ax(to.right, 1),
    [b, d] = ax(to.up, -1);
  if (a * d - b * c < 0.3 || a * d - b * c > 3.1) return null;
  return [a, b, c, d];
}
function windowAt(a, x, y, r, warp) {
  if (x < r || y < r || x >= a.w - 1 - r || y >= a.h - 1 - r) return null;
  const size = (2 * r + 1) ** 2,
    values = new Float32Array(size);
  let sum = 0,
    xx = 0,
    k = 0;
  for (let j = -r; j <= r; j++)
    for (let i = -r; i <= r; i++) {
      const u = warp ? x + warp[0] * i + warp[1] * j : x + i,
        b = warp ? y + warp[2] * i + warp[3] * j : y + j;
      if (u < 0 || b < 0 || u >= a.w - 1 || b >= a.h - 1) return null;
      const v = at(a.data, a.w, u, b);
      values[k++] = v;
      sum += v;
      xx += v * v;
    }
  const variance = xx - (sum * sum) / size;
  if (variance < size * 2.7) return null;
  const inv = 1 / Math.sqrt(variance);
  for (let k = 0; k < size; k++) values[k] = (values[k] - sum / size) * inv;
  return values;
}
function matchCost(t, a, x, y, r) {
  if (x < r || y < r || x >= a.w - 1 - r || y >= a.h - 1 - r) return 2;
  let sum = 0,
    ss = 0,
    n = 0,
    st = 0;
  for (let j = -r; j <= r; j++)
    for (let i = -r; i <= r; i++) {
      const v = at(a.data, a.w, x + i, y + j);
      sum += v;
      ss += v * v;
      st += t[n++] * v;
    }
  const varB = ss - (sum * sum) / n;
  return varB < 1.8 * n ? 2 : 1 - st / Math.sqrt(varB);
}
function align(old, cur, f, x, y, wide, warp) {
  if (x < -12 || x > cur.w + 12 || y < -12 || y > cur.h + 12) return null;

  let ambiguity = false,
    confidence;
  for (let l = wide ? 2 : 1; l >= 0; l--) {
    const scale = 1 << l,
      r = l === 0 ? 3 : 2;
    const a = old.levels[l],
      b = cur.levels[l];
    const u = (f.x + 0.5) / scale - 0.5,
      v = (f.y + 0.5) / scale - 0.5;
    const t = windowAt(a, u, v, r, warp);
    if (!t) {
      if (l) continue;
      return null;
    }
    const cx = (x + 0.5) / scale - 0.5,
      cy = (y + 0.5) / scale - 0.5;
    let bx = cx,
      by = cy,
      best = matchCost(t, b, cx, cy, r);
    if (best > 1e-5 || l === 1) {
      const span = l === 2 ? 4 : l === 1 ? (wide ? 2 : 4) : 2;
      const x0 = Math.max(r, Math.round(cx) - span),
        x1 = Math.min(b.w - r - 2, Math.round(cx) + span);
      const y0 = Math.max(r, Math.round(cy) - span),
        y1 = Math.min(b.h - r - 2, Math.round(cy) + span);
      const w = b.w,
        d = b.data;
      let alt = 2;
      for (let iy = y0; iy <= y1; iy++)
        for (let ix = x0; ix <= x1; ix++) {
          let sum = 0,
            sqsum = 0,
            n = 0,
            st = 0;
          for (let j = -r; j <= r; j++) {
            const start = (iy + j) * w + ix;
            for (let i = -r; i <= r; i++) {
              const z = d[start + i];
              sum += z;
              sqsum += z * z;
              st += t[n++] * z;
            }
          }
          const variance = sqsum - (sum * sum) / n;
          const val = variance > n * 1.8 ? 1 - st / Math.sqrt(variance) : 2;
          const apart = sq(bx - ix) + sq(by - iy) > 5;
          if (val < best) {
            if (apart) alt = best;
            best = val;
            bx = ix;
            by = iy;
          } else if (apart && val < alt) alt = val;
        }
      if (l === 1) ambiguity = alt - best < 0.006;
      if (best > 0.58 && l === 2) continue;
      if (best > 0.32 && !l) return null;
      if (best > 0.00001 && best < 0.48) {
        const offset = (m, p) =>
          m + p - 2 * best > 0.002 && m < 1.7 && p < 1.7
            ? clamp((0.5 * (m - p)) / (m + p - 2 * best), -0.65, 0.65)
            : 0;
        const ox = offset(matchCost(t, b, bx - 1, by, r), matchCost(t, b, bx + 1, by, r));
        const oy = offset(matchCost(t, b, bx, by - 1, r), matchCost(t, b, bx, by + 1, r));
        bx += ox;
        by += oy;
      }
    }
    confidence = best;
    x = (bx + 0.5) * scale - 0.5;
    y = (by + 0.5) * scale - 0.5;
  }
  if (ambiguity || confidence > 0.22 || !Number.isFinite(x + y)) return null;
  return { x, y, cost: confidence };
}
function observation(f, m, view) {
  const { right, up, back } = view.basis;
  const u = (m.x - view.cx) / view.fx,
    v = (view.cy - m.y) / view.fy;
  const a = add(right, scale(back, u)),
    b = add(up, scale(back, v));
  return {
    f,
    x: m.x,
    y: m.y,
    a,
    b,
    ray: bearing(view, m.x, m.y),
    cost: m.cost,
    u: dot(a, f.ray),
    v: dot(b, f.ray),
    zoom: view.fx / Math.max(0.5, -dot(f.ray, back)),
  };
}
function track(key, view, prior, wide) {
  const { right, up, back } = view.basis;
  const matches = [];
  for (const f of key.items) {
    const d = f.depth || Math.min(f.ground, 3.8);
    const r = add(f.ray, scale(prior, -1 / d));
    const z = -dot(r, back);
    if (z < 0.2) continue;
    const warp =
      wide && (!f.depth || Math.abs(f.depth / f.ground - 1) < 0.25) ? planeWarp(key.view, view, f, r) : null;
    const m = align(
      key.view,
      view,
      f,
      view.cx + (view.fx * dot(right, r)) / z,
      view.cy - (view.fy * dot(up, r)) / z,
      wide,
      warp
    );
    if (!m) continue;
    matches.push(observation(f, m, view));
  }
  return matches;
}
// The camera rotations are known. With r a feature bearing from
// the keyframe, d its axial depth and t the unknown translation,
// (d*r - t) must fall on the observed ray. Its two perpendiculars
// a,b therefore yield a·t/d = a·r and b·t/d = b·r. Scale each row
// to pixels before voting on a common 3D translation.
function equation(m, d, w) {
  const a = scale(m.a, m.zoom / d),
    b = scale(m.b, m.zoom / d);
  return { m, a, b, u: m.u * m.zoom, v: m.v * m.zoom, w };
}
// Weighted symmetric 3x3 normal equations. Reject poorly conditioned pairs.
function solve(rows) {
  let a = 0,
    b = 0,
    c = 0,
    d = 0,
    e = 0,
    f = 0,
    x = 0,
    y = 0,
    z = 0;
  for (const row of rows) {
    const { a: p, b: q, u, v, w } = row;
    a += w * (p[0] * p[0] + q[0] * q[0]);
    b += w * (p[0] * p[1] + q[0] * q[1]);
    c += w * (p[0] * p[2] + q[0] * q[2]);
    d += w * (p[1] * p[1] + q[1] * q[1]);
    e += w * (p[1] * p[2] + q[1] * q[2]);
    f += w * (p[2] * p[2] + q[2] * q[2]);
    x += w * (p[0] * u + q[0] * v);
    y += w * (p[1] * u + q[1] * v);
    z += w * (p[2] * u + q[2] * v);
  }
  const aa = d * f - e * e,
    ab = c * e - b * f,
    ac = b * e - c * d,
    bb = a * f - c * c,
    bc = b * c - a * e,
    cc = a * d - b * b;
  const det = a * aa + b * ab + c * ac;
  if (!(det > 0.00001 * (a + d + f) ** 3)) return null;
  return [(aa * x + ab * y + ac * z) / det, (ab * x + bb * y + bc * z) / det, (ac * x + bc * y + cc * z) / det];
}
const err = (r, t) => sq(dot(r.a, t) - r.u) + sq(dot(r.b, t) - r.v);
function consensus(rows, maxDistance) {
  const n = rows.length;
  if (n < 6) return null;
  let best = null,
    quality = 0;
  function inspect(t) {
    if (!t || norm(t) > maxDistance) return;
    let q = 0;
    for (const row of rows) q += row.w * Math.max(0, 1 - err(row, t) / 1.44);
    if (q > quality) {
      quality = q;
      best = t;
    }
  }
  inspect(ZERO);
  inspect(solve(rows));
  // Two-feature hypotheses with deterministic replay. The final inliers
  // must span an area, preventing a single strong edge from moving the camera.
  let rng = 3123;
  const choose = () => rows[((rng = (Math.imul(rng, 1664525) + 1013904223) >>> 0) >>> 8) % n];
  for (let i = 0; i < 80; i++) {
    const a = choose(),
      b = choose();
    if (a !== b) inspect(solve([a, b]));
  }
  if (!best) return null;
  for (const cap of [1.32, 0.82, 0.59]) {
    const ins = rows.filter(r => err(r, best) <= cap * cap);
    if (ins.length < 5) return null;
    const next = solve(ins);
    if (!next) return null;
    best = next;
  }
  const ins = rows.filter(r => err(r, best) < 0.64);
  if (ins.length < 6 || ins.length < 0.28 * n || norm(best) > maxDistance) return null;
  let x = 0,
    y = 0,
    xx = 0,
    yy = 0,
    xy = 0,
    ss = 0;
  for (const r of ins) {
    const { m } = r;
    x += m.x;
    y += m.y;
    xx += sq(m.x);
    yy += sq(m.y);
    xy += m.x * m.y;
    ss += err(r, best);
  }
  const k = ins.length;
  xx = xx / k - sq(x / k);
  yy = yy / k - sq(y / k);
  xy = xy / k - (x * y) / (k * k);
  if ((xx + yy - Math.hypot(xx - yy, 2 * xy)) / 2 < 14) return null;
  return { move: best, count: k, rms: Math.sqrt(ss / k), rows: ins };
}
// A floor-based baseline gives scale to off-floor features. A second
// sighting can determine range only when the two rays have parallax.
function propagate(view, result) {
  const retained = [];
  const move = result.fit.move;
  for (const m of result.matches) {
    const f = m.f;
    let d = f.depth,
      age = f.age,
      base = f.base || 0;
    const du = dot(m.a, move),
      dv = dot(m.b, move);
    const change = m.zoom * Math.hypot(m.u, m.v);
    const error = z => m.zoom * Math.hypot(m.u - du / z, m.v - dv / z);
    if (d && error(d) > 1.15) d = 0;
    if (change > 1.8) {
      const range = (m.u * du + m.v * dv) / (m.u * m.u + m.v * m.v);
      if (range > 0.32 && range < 9 && error(range) < 0.57) {
        const weight = Math.min(100, sq(change));
        if (d && error(d) < 0.83) d = (d * base + range * weight) / (base + weight);
        else if (!d) {
          d = range;
          base = 0;
        }
        base = Math.min(400, base + weight);
      }
    }
    if (!d) continue;
    const next = -dot(view.basis.back, add(scale(f.ray, d), scale(move, -1)));
    if (next > 0.32 && next < 9) retained.push({ x: m.x, y: m.y, depth: next, age: age + 1, base });
  }
  return retained;
}
// A fast tilt can remove many of the floor corners at once. The last
// measured depths can provide scale for a short patch of similar depth.
// Keep the visual consensus: velocity alone is not a measurement.
function bridge(key, view, matches) {
  if (matches.length < 12 || view.frame.time - key.view.frame.time > 240 || !key.distance) return null;
  const rows = matches.map(m => equation(m, m.f.depth || key.distance, (m.f.depth ? 1 : 0.52) / (1 + 4 * m.cost)));
  const fit = consensus(rows, 0.38);
  if (!fit || fit.count < 8 || fit.count < matches.length * 0.32) return null;
  return fit;
}
function estimate(key, view, predicted, wide = false) {
  const matches = track(key, view, delta(predicted, key.pose), wide);
  return measure(key, view, matches);
}
function measure(key, view, matches) {
  const floor = [],
    scene = [];
  for (const m of matches) {
    const f = m.f;
    if (f.depth > 0) scene.push(equation(m, f.depth, 1 / (1 + 4 * m.cost)));
    if (
      f.ground < 4.2 &&
      f.ray[1] < -0.22 &&
      m.ray[1] < -0.15 &&
      (!f.depth || Math.abs(f.depth / f.ground - 1) < 0.2)
    ) {
      floor.push(equation(m, f.ground, Math.min(1, sq(f.ray[1] * 1.8)) / (1 + 4 * m.cost)));
    }
  }
  const grounded = consensus(floor, 0.85);
  let fit = grounded,
    source = "floor";
  if (scene.length >= 6) {
    const mapped = consensus(scene, 0.85);
    if (
      mapped &&
      (!fit ||
        fit.count < 9 ||
        (mapped.count >= 12 &&
          mapped.count >= 0.8 * fit.count &&
          norm(add(mapped.move, scale(fit.move, -1))) > 0.045))
    ) {
      fit = mapped;
      source = "scene";
    }
  }
  if (!fit) {
    fit = bridge(key, view, matches);
    source = "neighbors";
  }
  if (!fit) return null;
  const pose = plus(key.pose, fit.move);
  if (pose.height < 0.3 || pose.height > 2.8) return null;
  return { pose, fit, matches, source };
}
// Test periodic aliases on a distributed set of patches. A floor with a
// repeated motif and no unique landmarks cannot determine a displacement.
function repeated(view) {
  const { w, h, data } = view.levels[0];
  const equalShift = (step, span) => {
    let sum = 0,
      n = 0;
    for (let y = 5; y < h - span - 4; y += 7)
      for (let x = 5; x < w - span - 4; x += 7) {
        const i = y * w + x;
        sum += Math.abs(data[i] - data[i + step]);
        n++;
        if (sum > 65) return false;
      }
    return n > 30 && sum / n < 0.4;
  };
  for (let d = 3; d <= 16; d++) if (equalShift(d, d) || equalShift(w * d, d)) return true;
  return false;
}
// Rotate a transposed pixel array to the previous device axes. Renderer
// and touchscreen keep working in actual screen coordinates.
function orient(frame, basis) {
  if (!basis || Math.abs(dot(frame.basis.right, basis.up)) < 0.94) return frame;
  const { w, h, optics } = frame,
    grey = new Uint8Array(w * h),
    s = frame.basis;
  const clockwise = dot(s.right, basis.up) < 0;
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      grey[clockwise ? x * h + h - 1 - y : (w - 1 - x) * h + y] = frame.grey[y * w + x];
    }
  const a = clockwise ? 1 : -1;
  const candidates = frame.candidates?.map(b => ({ right: scale(b.up, a), up: scale(b.right, -a), back: b.back }));
  return {
    ...frame,
    candidates,
    grey,
    w: h,
    h: w,
    optics: { tx: optics.ty, ty: optics.tx },
    basis: { right: scale(s.up, a), up: scale(s.right, -a), back: s.back },
  };
}
function unchanged(a, b) {
  if (a.w !== b.w || a.h !== b.h) return false;
  let sum = 0,
    n = 0;
  for (let i = 11; i < a.grey.length; i += 31) {
    const diff = Math.abs(a.grey[i] - b.grey[i]);
    if (diff > 3) return false;
    sum += diff;
    n++;
  }
  return n > 0 && sum / n < 0.65;
}
// Scale check for an elevated surface (desk, counter). Compare changes of
// velocity over the SAME exposures, never integrate a sensor into position.
// Removing the mean eliminates the unknown speed at the start of the window.
function metricCheck() {
  const intervals = [],
    votes = [];
  let ratio = 1,
    gain = 1,
    last = null,
    correlation = 0,
    lastVote = -Infinity;
  function observe(frame, pos, lag) {
    // Restrict inertial evidence to the same matched exposure.
    if (lag) frame = { ...frame, time: frame.time - 20 * lag };
    const first = last;
    last = { time: frame.time, pos };
    const duration = frame.time - first?.time;
    const samples = frame.motion;
    if (!first || !samples?.length || !(duration >= 24 && duration < 245)) {
      intervals.length = 0;
      correlation = 0;
      return;
    }
    let speed = ZERO,
      shift = ZERO,
      start = first.time,
      lastAcceleration = null;
    for (let j = 0; j < samples.length; j++) {
      const s = samples[j];
      if (s.time <= start || s.time > frame.time) continue;
      if (
        !Number.isFinite(s.time) ||
        s.time - start > 60 ||
        s.a?.length !== 3 ||
        !s.a.every(Number.isFinite) ||
        norm(s.a) > 24
      ) {
        intervals.length = 0;
        return;
      }
      const dt = (s.time - start) * 0.001;
      const change = scale(s.a, dt);
      shift = add(shift, scale(add(speed, scale(change, 0.5)), dt));
      speed = add(speed, change);
      start = s.time;
      lastAcceleration = s.a;
    }
    if (start <= first.time || frame.time - start > 44) {
      intervals.length = 0;
      return;
    }
    const tail = (frame.time - start) * 0.001;
    const change = scale(lastAcceleration, tail);
    shift = add(shift, scale(add(speed, scale(change, 0.5)), tail));
    speed = add(speed, change);
    const optical = delta(pos, first.pos),
      travel = norm(optical);
    if ((travel * 1000) / duration > 4) {
      intervals.length = 0;
      return;
    }
    intervals.push({
      speed,
      v: scale(shift, 1000 / duration),
      w: scale(optical, 1000 / duration),
      time: first.time,
    });
    while (intervals.length > 24 || frame.time - intervals[0].time > 1180) intervals.shift();
    if (intervals.length >= 7 && frame.time - intervals[0].time >= 680) {
      let dv = ZERO,
        v = ZERO,
        w = ZERO,
        vi = 0,
        vo = 0,
        mixed = 0;
      for (const row of intervals) {
        const a = add(dv, row.v);
        dv = add(dv, row.speed);
        vi += dot(a, a);
        vo += dot(row.w, row.w);
        mixed += dot(a, row.w);
        v = add(v, a);
        w = add(w, row.w);
      }
      const n = intervals.length;
      vi -= dot(v, v) / n;
      vo -= dot(w, w) / n;
      mixed -= dot(v, w) / n;
      if (vo / n > 0.022 && vi / n > 0.006) {
        correlation = mixed / Math.sqrt(vi * vo);
        // Blend the ratio of RMS changes with the regression slope.
        // Both are evaluated after cancelling constant velocity.
        const observed = Math.sqrt(vi / vo) * (0.5 + 0.5 * correlation);
        if (correlation > 0.83 && observed > 0.2 && observed < 1.6 && frame.time - lastVote >= 90) {
          votes.push({ time: frame.time, observed });
          lastVote = frame.time;
          while (votes.length > 20 || frame.time - votes[0].time > 5000) votes.shift();
          if (votes.length >= 4) {
            const sorted = votes.map(v => v.observed).sort((a, b) => a - b);
            const median = sorted[Math.floor(sorted.length / 2)];
            if (sorted.filter(x => Math.abs(x - median) < 0.16).length >= Math.max(4, 0.6 * sorted.length)) {
              if (median < 0.73) ratio = clamp(median, 0.25, 0.76);
              else if (median > 0.86) ratio = 1;
            }
          }
        }
      }
    }
    // Never pull an idle image sideways as delayed evidence arrives.
    const maxStep = Math.min(0.09, (0.7 * travel) / Math.max(0.35, Math.hypot(pos.x, pos.z)));
    if (travel > 0.002) gain += clamp(ratio - gain, -maxStep, maxStep);
  }
  function apply(frame, pos) {
    if (gain === 1) return pos;
    return {
      x: pos.x * gain,
      z: pos.z * gain,
      height: frame.heightMetres + gain * (pos.height - frame.heightMetres),
    };
  }
  return {
    observe,
    apply,
    get gain() {
      return gain;
    },
    get correlation() {
      return correlation;
    },
  };
}
// Brief wrist turns around the camera's optical centre can look like a
// translation when the sensors and exposure are slightly out of phase.
// Compare path length with angular travel. Walking an arc of room scale
// or taking a step straight ahead must immediately restore unit gain.
function rotationGuard() {
  let last = null,
    filtered = null,
    turn = false;
  const window = [];
  return (view, pos, metric) => {
    const b = view.basis,
      time = view.frame.time,
      from = last;
    last = { time, b, pos };
    if (!from || time - from.time > 260 || time <= from.time) {
      window.length = 0;
      turn = false;
      return (filtered = pos);
    }
    const a = from.b;
    const angle = Math.acos(clamp((dot(a.right, b.right) + dot(a.up, b.up) + dot(a.back, b.back) - 1) / 2, -1, 1));
    const d = distance(pos, from.pos);
    window.push({ time, angle, d });
    while (window.length > 36 || time - window[0].time > 1150) window.shift();
    let travel = 0,
      arc = 0,
      step = 0,
      sweep = 0;
    for (const row of window) {
      travel += row.d;
      arc += row.angle;
      if (time - row.time < 240) {
        step += row.d;
        sweep += row.angle;
      }
    }
    if (
      metric.gain !== 1 ||
      travel > Math.max(0.32, arc * 0.55) ||
      (step > Math.max(0.1, sweep * 0.55) && (step > 0.13 || sweep < 0.09)) ||
      (d > 0.025 && angle < 0.035)
    )
      turn = false;
    else if (arc > 0.56 && travel < Math.min(0.37, 0.33 * arc) && metric.correlation < 0.62) turn = true;
    else if (arc < 0.11 && travel > 0.025) turn = false;
    if (!turn && filtered === from.pos) return (filtered = pos);
    // If the accelerometer confirms a change of metric scale, gradually
    // retire any wrist correction while moving. Never slide at rest.
    if (metric.gain !== 1) {
      const offset = delta(filtered, from.pos);
      const length = norm(offset);
      if (length <= d * 0.4) return (filtered = pos);
      return (filtered = plus(pos, scale(offset, 1 - (d * 0.4) / length)));
    }
    const diff = delta(pos, from.pos);
    return (filtered = plus(filtered, scale(diff, turn ? 0.2 : 1)));
  };
}
// Match a video exposure to a recent device attitude when the browser
// reports only presentation time. Test the same measured correspondences;
// a candidate must explain more of them by one rigid translation.
const rank = r => r.fit.count * (1.0 - 1.6 * sq(r.fit.rms));
function synchronized(key, view, result, prior, predicted, candidates) {
  if (!candidates?.length || result.fit.count < 8) return result;
  // A modest continuity penalty breaks ties between similar fits. A
  // measured offset with enough support wins even on a change of speed.
  const score = r => rank(r) - r.fit.count * Math.min(0.38, 3.8 * distance(r.pose, predicted));
  let best = result,
    q = score(result);
  for (let i = 0; i < candidates.length; i++) {
    if (i === prior) continue;
    const basis = candidates[i];
    if (dot(basis.back, view.basis.back) > 0.9999996 && dot(basis.right, view.basis.right) > 0.9999996) continue;
    const other = { ...view, basis };
    const revised = result.matches.map(m => observation(m.f, m, other));
    const candidate = measure(key, other, revised);
    if (!candidate) continue;
    const quality = score(candidate) - 0.55 * Math.abs(i - prior);
    if (quality > q + Math.max(1.25, 0.085 * q)) {
      best = candidate;
      q = quality;
      best.lag = i;
    }
  }
  return best;
}

function makeTracker() {
  const metric = metricCheck(),
    condition = rotationGuard();
  // The presentation-only candidates are spaced 20 ms apart.
  let timing = 0,
    verification = null,
    heldOnce = false;
  const keys = [];
  let root,
    last,
    prev,
    active,
    lastRoot = -Infinity,
    waiting = false,
    quiet;
  function remember(key, protect) {
    active = key;
    if (!root || protect) root = key;
    if (!keys.includes(key)) keys.push(key);
    if (keys.length > 24) keys.splice(keys[0] === root ? 1 : 0, 1);
  }
  function observe(frame) {
    waiting = false;
    if (frame.w < 24 || frame.h < 24 || frame.grey.length !== frame.w * frame.h || !frame.basis || !frame.optics)
      return null;
    frame = orient(frame, last?.view.basis);
    let lag = frame.candidates?.[timing] ? timing : 0;
    if (frame.candidates) frame = { ...frame, basis: frame.candidates[lag] };
    const view = prepare(frame);
    if (!root) {
      const pose = { x: 0, z: 0, height: frame.heightMetres },
        key = select(view, pose);
      if (key.items.filter(f => f.ground < 4.2).length < 7) return null;
      remember(key, true);
      last = key;
      metric.observe(frame, pose, lag);
      condition(view, pose, metric);
      return { id: frame.id, pose, inliers: 0, keys: keys.length, source: "origin" };
    }
    if (repeated(view)) return null;
    const back = dot(last.view.basis.back, view.basis.back),
      right = dot(last.view.basis.right, view.basis.right);
    let revision = null;
    if (Math.min(back, right) < 0.99998 && unchanged(last.view.frame, frame)) {
      // A video frame can also LEAD the sensor. Re-test the last actual
      // flow against its original reference, never against a duplicate.
      // If a better attitude cannot be verified it is the video that is
      // stale: hold position until the next image arrives.
      if (verification && frame.time - verification.time < 420 && quiet !== root) {
        const { ref, matches, quality } = verification;
        const revised = measure(
          ref,
          view,
          matches.map(m => observation(m.f, m, view))
        );
        if (revised && revised.fit.count >= 10 && rank(revised) > quality + Math.max(3, 0.16 * quality))
          revision = revised;
      }
      if (!revision) {
        waiting = true;
        return null;
      }
    }
    if (
      quiet &&
      Math.min(dot(quiet.view.basis.back, view.basis.back), dot(quiet.view.basis.right, view.basis.right)) >
        0.999999 &&
      unchanged(quiet.view.frame, frame)
    ) {
      const pose = quiet.pose;
      prev = last;
      last = { ...quiet, view };
      metric.observe(frame, pose, lag);
      return {
        id: frame.id,
        lag,
        pose: condition(view, metric.apply(frame, pose), metric),
        inliers: quiet.inliers,
        keys: keys.length,
        source: "rest",
      };
    }
    // Velocity predicts a patch search centre only. It never advances the pose.
    const dt = frame.time - last.view.frame.time;
    let predicted = last.pose;
    if (prev && dt > 0 && dt < 1650) {
      const stride = last.view.frame.time - prev.view.frame.time;
      if (stride > 0 && stride < 350)
        predicted = plus(
          last.pose,
          scale(
            delta(last.pose, prev.pose),
            clamp(dt / stride, 0, Math.min(14, 0.58 / Math.max(0.001, distance(last.pose, prev.pose))))
          )
        );
    }
    let solved = revision,
      used = revision ? verification.ref : null;
    const tryKey = (k, wide = false, prior = predicted) => {
      if (dot(k.view.basis.back, view.basis.back) < 0.89) return;
      const r = estimate(k, view, prior, wide);
      if (r) {
        solved = r;
        used = k;
      }
    };
    if (
      !solved &&
      active !== root &&
      frame.time - lastRoot > 550 &&
      dot(root.view.basis.back, view.basis.back) > 0.98 &&
      distance(last.pose, root.pose) < 0.55
    ) {
      lastRoot = frame.time;
      tryKey(root, true);
    }
    if (!solved) tryKey(active, !prev || dt > 200);
    // A large sensor lead can put all the matches outside their search
    // patches. Retry once with an older attitude, never a new origin.
    if (!solved && frame.candidates?.length >= 4 && dt < 280) {
      const index = lag < 2 ? 3 : 0;
      const basis = frame.candidates[index];
      const alternative = { ...view, basis };
      const retry = estimate(last, alternative, predicted, true);
      if (retry) {
        solved = retry;
        used = last;
        timing = lag = index;
        frame.basis = view.basis = basis;
      }
    }
    if (!solved && dt > 350) tryKey({ ...last, items: last.items.map(f => ({ ...f, depth: 0 })) }, true);
    if (!solved) tryKey(last, true);
    if (!solved && dt < 255) tryKey(select(last.view, last.pose), false, last.pose);
    if (!solved) {
      const nearby = keys
        .filter(k => k !== last && k !== active && dot(k.view.basis.back, view.basis.back) > 0.9)
        .sort((a, b) => distance(a.pose, predicted) - distance(b.pose, predicted));
      for (const candidate of nearby.slice(0, 2)) {
        tryKey(candidate, true, candidate.pose);
        if (solved) break;
      }
    }
    if (!solved) return null;
    if (!revision) solved = synchronized(used, view, solved, lag, predicted, frame.candidates);
    else {
      const superseded = quiet === root ? -1 : keys.indexOf(quiet);
      if (superseded >= 0) keys.splice(superseded, 1);
    }
    if (solved.lag != null) {
      timing = lag = solved.lag;
      frame.basis = view.basis = frame.candidates[lag];
    }
    // A late attitude can make an ongoing arc look like an abrupt reverse
    // step. Keep the paired preview for one exposure to let the sensor
    // catch up. A real reversal is measured again, never blocked twice.
    const movement = delta(solved.pose, last.pose);
    const turning =
      Math.min(dot(last.view.basis.back, view.basis.back), dot(last.view.basis.right, view.basis.right)) < 0.9999;
    if (
      !revision &&
      !heldOnce &&
      verification?.turning &&
      Math.min(back, right) > 0.99999 &&
      dt > 0 &&
      dt < 145 &&
      frame.time - verification.time < 350 &&
      norm(movement) > 0.065 &&
      dot(movement, verification.movement) < -0.001
    ) {
      heldOnce = waiting = true;
      return null;
    }
    heldOnce = false;
    verification = {
      time: frame.time,
      ref: used,
      matches: solved.matches,
      quality: rank(solved),
      movement,
      turning,
    };
    view.frame.basis = view.basis;
    const { pose, fit } = solved;
    const key = select(view, pose, propagate(view, solved));
    const depths = key.items
      .filter(f => f.depth && f.base >= 2)
      .map(f => f.depth)
      .sort((a, b) => a - b);
    if (depths.length >= 6 && solved.source !== "neighbors") {
      key.distance = depths[Math.floor(depths.length / 2)];
      key.observed = frame.time;
    } else if (frame.time - last.observed < 850) {
      key.distance = last.distance;
      key.observed = last.observed;
    }
    const rekey =
      distance(pose, used.pose) > 0.17 || dot(used.view.basis.back, view.basis.back) < 0.99 || fit.count < 12;
    if (rekey) remember(key);
    else active = used;
    prev = last;
    last = key;
    key.inliers = fit.count;
    quiet = key;
    metric.observe(frame, pose, lag);
    return {
      id: frame.id,
      lag,
      pose: condition(view, metric.apply(frame, pose), metric),
      gain: metric.gain,
      correlation: metric.correlation,
      inliers: fit.count,
      keys: keys.length,
      source: solved.source,
    };
  }
  function pin(id) {
    const k = [last, prev].find(k => k?.view.frame.id === id);
    if (!k) return false;
    remember(k, true);
    return true;
  }
  return {
    observe,
    pin,
    get waitingForVideo() {
      return waiting;
    },
    get keyCount() {
      return keys.length;
    },
  };
}

if (typeof module === "object" && module.exports) {
  module.exports = { makeTracker };
} else {
  const tracker = makeTracker();
  self.onmessage = ({ data }) => {
    if (data.kind === "pin") {
      self.postMessage({ kind: "pin", id: data.id, ok: tracker.pin(data.id) });
      return;
    }
    if (data.kind !== "frame") return;
    const { frame } = data;
    try {
      const result = tracker.observe(frame);
      self.postMessage({ kind: "result", id: frame.id, result, waitingForVideo: tracker.waitingForVideo });
    } catch (_) {
      self.postMessage({ kind: "error", id: frame.id });
    }
  };
}
