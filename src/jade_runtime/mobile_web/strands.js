/* VTube Physics Lab. Skinned hair over an animated mesh. No Cubism dependency. */
((host) => {
  "use strict";

  function check(condition) {
    if (!condition) throw Error("Incompatible hair profile");
  }
  const limit = (x) => x / Math.sqrt(1 + x * x);

  class Strand {
    constructor(profile) {
      const [hz, damping, travel, lift, spread] = profile;
      check(
        profile.length === 5 &&
          profile.every(Number.isFinite) &&
          hz >= 0.5 &&
          hz <= 7 &&
          damping >= 0.28 &&
          damping <= 1.3 &&
          travel >= 0 &&
          travel <= 600 &&
          lift >= 0 &&
          lift <= 240 &&
          Math.abs(spread) <= 1,
      );
      this.omega = 2 * Math.PI * hz;
      this.damping = damping;
      this.travel = travel;
      this.lift = lift;
      this.spread = spread;
      this.axis = new Float64Array(8);
    }

    spring(offset, target, dt) {
      // Same driven, damped step as src/physics.mjs, in place for rendering.
      const a = this.axis;
      const w = this.omega;
      const acc = w * w * (target - a[offset]) - 2 * this.damping * w * a[offset + 1];
      a[offset + 1] += acc * dt;
      a[offset] += a[offset + 1] * dt;
    }

    advance(x, y, dt) {
      const a = this.axis;
      if (!dt) {
        a.fill(0);
        a[0] = a[2] = x;
        a[4] = a[6] = y;
        return;
      }
      this.spring(0, x, dt);
      this.spring(2, a[0], dt);
      this.spring(4, y, dt);
      this.spring(6, a[4], dt);
    }

    resolve(x, y, roll) {
      const a = this.axis,
        l = this.spread;
      const u = a[0] - x,
        v = a[2] - x,
        h = a[4] - y,
        k = a[6] - y;
      const mid = limit(1.48 * u + 0.2 * roll + l * (0.43 * h + 0.12 * Math.abs(u)));
      const tip = limit(1.55 * v + 0.29 * roll + l * (0.62 * k + 0.2 * Math.abs(v)));
      this.mx = this.travel * mid * 0.53;
      this.tx = this.travel * tip;
      this.my = this.lift * (0.49 * limit(1.34 * h) - 0.18 * mid * mid);
      this.ty = this.lift * (limit(1.65 * k) - 0.48 * tip * tip);
    }
  }

  class Panel {
    constructor(data, strands) {
      const { uv, indices, bind, weights, count } = data;
      const n = uv.length / 2;
      check(
        Number.isInteger(count) &&
          count > 2 &&
          Number.isInteger(n) &&
          n > 2 &&
          n <= 16000 &&
          bind.length === n * 5 &&
          weights.length === n * 6 &&
          indices.length % 3 === 0 &&
          indices.length &&
          uv.every((f) => Number.isFinite(f) && f >= 0 && f <= 1) &&
          weights.every(Number.isFinite) &&
          bind.every(Number.isFinite) &&
          indices.every((i) => Number.isInteger(i) && i >= 0 && i < n),
      );
      for (let b = 0, k = 0; b < bind.length; b += 5, k += 6) {
        for (let j = 0; j < 3; j++)
          check(Number.isInteger(bind[b + j]) && bind[b + j] >= 0 && bind[b + j] < count);
        check(strands[weights[k]] && strands[weights[k + 3]]);
      }
      check(
        (data.turn.length === 0 || data.turn.length === uv.length) &&
          data.turn.every((n) => Number.isFinite(n) && Math.abs(n) <= 600),
      );
      this.turn = new Float32Array(data.turn);
      this.fitX = 0;
      this.fitY = 0;
      this.side = 0;
      this.uv = new Float32Array(uv);
      this.indices = new Uint16Array(indices);
      this.vertices = new Float32Array(uv.length);
      this.bind = new Float32Array(bind);
      this.weights = new Float32Array(weights);
      this.strands = strands;
      this.count = count;
      this.grid = data.grid;
      this.free = data.probes.filter((item) => item.kind === "free");
      this.base = new Float32Array(uv.length);
      if (this.grid) {
        const [start, columns, rows] = this.grid;
        check(
          this.grid.length === 3 &&
            this.grid.every(Number.isInteger) &&
            start >= 0 &&
            columns > 1 &&
            columns <= 81 &&
            rows > 1 &&
            rows <= 81 &&
            start + columns * rows <= n,
        );
      }
      for (const { root, tip, stride } of this.free)
        check(
          Number.isInteger(root) &&
            Number.isInteger(tip) &&
            (stride === 3 || stride === 5) &&
            root >= stride >> 1 &&
            tip > root &&
            tip + (stride >> 1) < n &&
            (tip - root) % stride === 0,
        );
    }

    pose(v, unit) {
      check(v.length === 2 * this.count);
      const b = this.bind,
        w = this.weights,
        out = this.vertices,
        s = this.strands;
      const base = this.base;
      for (let i = 0, j = 0; i < base.length; i += 2, j += 5) {
        const a = b[j] * 2,
          u = b[j + 1] * 2,
          t = b[j + 2] * 2;
        base[i] = v[a] + (v[u] - v[a]) * b[j + 3] + (v[t] - v[a]) * b[j + 4];
        base[i + 1] = v[a + 1] + (v[u + 1] - v[a + 1]) * b[j + 3] + (v[t + 1] - v[a + 1]) * b[j + 4];
      }
      if (this.turn.length && this.fitX !== 0) {
        for (let i = 0; i < base.length; i += 2) {
          const d = this.turn[i + this.side];
          base[i] += this.fitX * d;
          base[i + 1] += this.fitY * d;
        }
      }
      const start = this.grid ? this.grid[0] * 2 : 0;
      const end = this.grid ? start + this.grid[1] * this.grid[2] * 2 : out.length;
      for (let i = start, k = start * 3; i < end; i += 2, k += 6) {
        const l = s[w[k]],
          r = s[w[k + 3]];
        out[i] =
          base[i] + unit * (l.mx * w[k + 1] + l.tx * w[k + 2] + r.mx * w[k + 4] + r.tx * w[k + 5]);
        out[i + 1] =
          base[i + 1] - unit * (l.my * w[k + 1] + l.ty * w[k + 2] + r.my * w[k + 4] + r.ty * w[k + 5]);
      }
      // Neighbouring fibres share tension when their separation becomes too small.
      if (this.grid) {
        const stride = this.grid[1] * 2;
        for (let row = start; row < end; row += stride) {
          for (let i = row + 2; i < row + stride; i += 2) {
            const dx = base[i] - base[i - 2],
              dy = base[i + 1] - base[i - 1];
            const limit2 = 0.2 * (dx * dx + dy * dy);
            const x = out[i] - out[i - 2] - dx,
              y = out[i + 1] - out[i - 1] - dy;
            const size = x * x + y * y;
            if (size > limit2) {
              const gain = Math.sqrt(limit2 / size);
              out[i] = out[i - 2] + dx + x * gain;
              out[i + 1] = out[i - 1] + dy + y * gain;
            }
          }
        }
      }
      for (const { root, tip, stride } of this.free) {
        const step = stride * 2,
          width = stride - 1;
        const d = s[w[root * 6]];
        let x = base[root * 2],
          y = base[root * 2 + 1];
        for (let i = root * 2; i <= tip * 2; i += step) {
          const m = w[i * 3 + 1],
            t = w[i * 3 + 2];
          const angle = 0.72 * limit((d.mx * m + d.tx * t) / 0.72);
          const co = Math.cos(angle),
            si = Math.sin(angle);
          if (i > root * 2) {
            // Rotate the segment itself. Translating its end can turn a curved
            // tip inside out when the head changes direction.
            const dx = base[i] - base[i - step],
              dy = base[i + 1] - base[i + 1 - step];
            const bounce = 1 + 0.054 * limit((d.my * m + d.ty * t) * 10);
            x += (co * dx - si * dy) * bounce;
            y += (si * dx + co * dy) * bounce;
          }
          for (let k = i - width; k <= i + width; k += 2) {
            const vx = base[k] - base[i],
              vy = base[k + 1] - base[i + 1];
            out[k] = x + co * vx - si * vy;
            out[k + 1] = y + si * vx + co * vy;
          }
        }
      }
      return out;
    }
  }

  class Rig {
    constructor(data) {
      check(
        data.format === "hair-v1" &&
          Number.isFinite(data.ppu) &&
          data.ppu > 0 &&
          data.panels.length > 0 &&
          data.panels.length <= 32 &&
          data.response.length > 0 &&
          data.response.length <= 96,
      );
      this.unit = 1 / data.ppu;
      this.strands = data.response.map((p) => new Strand(p));
      this.panels = data.panels.map((p) => new Panel(p, this.strands));
      this.last = null;
    }

    // x, y are positions, not pixels per frame. A long pause discards velocity.
    step(now, active, x, y, roll, turn = 0, tilt = 0.26 * roll) {
      if (!active) {
        this.last = null;
        return;
      }
      check(
        Number.isFinite(now) &&
          Number.isFinite(x) &&
          Number.isFinite(y) &&
          Number.isFinite(roll) &&
          Number.isFinite(turn) &&
          Number.isFinite(tilt),
      );
      const mag = Math.min(1, Math.abs(turn)) * this.unit;
      const dx = mag * Math.cos(tilt),
        dy = -mag * Math.sin(tilt);
      for (const p of this.panels) {
        p.side = turn > 0 ? 1 : 0;
        p.fitX = dx;
        p.fitY = dy;
      }
      const ms = this.last === null ? 0 : now - this.last;
      if (ms <= 0 || ms > 250) {
        if (ms === 0 && this.last !== null) return;
        for (const s of this.strands) s.advance(x, y, 0);
      } else {
        const n = Math.max(1, Math.ceil(ms * 0.12 - 1e-8));
        for (let i = 1; i <= n; i++) {
          const ax = this.x + ((x - this.x) * i) / n,
            ay = this.y + ((y - this.y) * i) / n;
          for (const s of this.strands) s.advance(ax, ay, ms / (n * 1000));
        }
      }
      this.last = now;
      this.x = x;
      this.y = y;
      for (const s of this.strands) s.resolve(x, y, roll);
    }
  }

  function attach(core, data) {
    // Attach outside other views, then release in reverse order.
    const raw = core.getModel();
    check(raw.canvasinfo.PixelsPerUnit === data.ppu);
    const rig = new Rig(data);
    const mapping = [];
    data.panels.forEach((spec, n) => {
      const i = raw.drawables.ids.indexOf(data.prefix + spec.name);
      check(i >= 0 && !mapping[i] && core.getDrawableVertexCount(i) === spec.count);
      mapping[i] = rig.panels[n];
    });
    const restore = {};
    const wrap = (name, fn) => {
      const old = (restore[name] = core[name]);
      core[name] = (i) => {
        const panel = mapping[i];
        return panel && rig.last !== null ? fn(panel, i, old) : old.call(core, i);
      };
    };
    wrap("getDrawableVertices", (p, i, fn) => p.pose(fn.call(core, i), rig.unit));
    wrap("getDrawableVertexUvs", (p) => p.uv);
    wrap("getDrawableVertexCount", (p) => p.uv.length / 2);
    wrap("getDrawableVertexIndices", (p) => p.indices);
    wrap("getDrawableVertexIndexCount", (p) => p.indices.length);
    return {
      rig,
      destroy() {
        Object.assign(core, restore);
      },
    };
  }

  host.StrandMotion = { Rig, attach };
})(globalThis);
