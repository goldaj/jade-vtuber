/* Portable Cubism attachment reader. Generated copies must stay byte-identical.
   All distances are expressed in the export's bind canvas. No face/wardrobe presets. */
(function (root) {
  "use strict";
  const rad = Math.PI / 180;
  const clamp = (t) => Math.max(0, Math.min(1, t));
  const ease = (t) => {
    t = clamp(t);
    return t * t * (3 - 2 * t);
  };
  const mix = (a, b, t) => a + (b - a) * t;
  const other = (side) => (side === "R" ? "L" : "R");
  const sides = ["R", "L"];

  // Separate motion and voice clocks. Only the sustain can wait for audio.
  class Player {
    constructor(data) {
      this.data = data;
      this.pose = Object.fromEntries(data.channels.map((k) => [k, 0]));
      this.hands = {};
      this.contact = null;
      this.run = null;
      this.previous = null;
      this.inertia = [0, 0];
      this.sleeve = [0, 0];
      this.last = null;
      this.crop = 0;
    }
    start(value, side, now, options = {}) {
      if (value === "keep") {
        if (!this.run || this.run.exiting || !this.run.clip.hold) return false;
        this.run.phrase = true;
        this.run.grace = now + 900;
        return true;
      }
      const clip = Object.hasOwn(this.data.clips, value) && this.data.clips[value];
      if (!clip || !["auto", "left", "right"].includes(side)) return false;
      const flip = side === "left" || (side === "auto" && !!options.mirror);
      const tracks = [],
        hands = {};
      for (const [key, curve] of Object.entries(clip.tracks)) {
        const name = flip && key[1] === "." ? other(key[0]) + key.slice(1) : key;
        tracks.push([name, curve, flip && ["lean", "sway", "hips", "twist"].includes(key) ? -1 : 1]);
      }
      for (const [key, hand] of Object.entries(clip.hands)) hands[flip ? other(key) : key] = hand;
      if (this.run) {
        this.previous = { pose: { ...this.pose }, hands: { ...this.hands }, at: now };
        this.complete("interrupted");
      }
      this.hands = hands;
      this.run = {
        value,
        clip,
        tracks,
        hands,
        flip,
        start: now,
        offset: 0,
        phrase: !!options.phrase,
        grace: now + (clip.hold || 0) + 900,
        notify: options.notify,
        started: false,
        reached: false,
        exiting: false,
      };
      return true;
    }
    complete(status) {
      const current = this.run;
      this.run = null;
      current?.notify?.(status);
    }
    stop(now, immediate = false) {
      if (this.run && !immediate)
        this.previous = { pose: { ...this.pose }, hands: { ...this.hands }, at: now };
      if (immediate) {
        this.previous = this.last = null;
        this.inertia.fill(0);
        this.sleeve.fill(0);
        this.hands = {};
        this.clear();
      }
      this.complete("interrupted");
    }
    clear() {
      this.contact = null;
      for (const key of this.data.channels) this.pose[key] = 0;
    }
    tick(now, speaking = false, tight = false) {
      const r = this.run,
        p = this.pose,
        last = this.last;
      if (!r && !this.previous && !last) return false;
      this.clear();
      if (r) {
        const c = r.clip;
        let t = Math.max(0, now - r.start);
        if (speaking) {
          r.grace = now + 280;
        }
        if (!r.exiting && r.phrase && c.hold && t >= c.hold) {
          if (speaking || now < r.grace) r.offset = t - c.hold;
          else r.exiting = true;
        }
        t -= r.offset;
        if (t >= c.duration) {
          this.complete(r.reached ? "confirmed" : "unavailable");
        } else {
          const index = ((c.frames - 1) * t) / c.duration,
            n = Math.min(Math.floor(index), c.frames - 2);
          for (const [name, values, sign] of r.tracks)
            p[name] = sign * mix(values[n], values[n + 1], index - n);
          this.hands = r.hands;
          for (const goal of c.contacts || []) {
            const w = ease(Math.min(t - goal.start + goal.ramp, goal.stop + goal.ramp - t) / goal.ramp);
            if (w) {
              const side = r.flip ? other(goal.side) : goal.side;
              (this.contact ??= {})[side] = {
                mesh: goal.mesh,
                row: goal.anchors[+r.flip],
                branch: r.flip ? -goal.branch : goal.branch,
                w,
              };
            }
          }
          if (t >= c.accent * 0.65 && t <= c.accent + (c.duration - c.accent) * 0.6) r.reached = true;
          if (!r.started && t > 0) {
            r.started = true;
            r.notify?.("started");
          }
        }
      }
      // Adapt smoothly to live pinch zoom without seeking or restarting the clip.
      this.crop = last ? mix(this.crop, +!!tight, clamp((now - last.at) / 140)) : +!!tight;
      if (this.crop)
        for (const s of sides) {
          p[s + ".arm"] -= Math.max(0, p[s + ".arm"] - 7) * 0.53 * this.crop;
          const inward = clamp((p[s + ".fore"] - 50) / 65) * 14 * this.crop;
          p[s + ".fore"] += inward;
          if (s + ".wrist" in p) p[s + ".wrist"] -= inward * 0.77;
        }
      if (this.previous) {
        const q = this.previous,
          t = ease((now - q.at) / 360);
        this.hands = { ...this.hands };
        for (const key of this.data.channels) p[key] = mix(q.pose[key], p[key], t);
        for (const s of sides) if (t < 0.56 && q.hands[s]) this.hands[s] = q.hands[s];
        if (t >= 1) this.previous = null;
        else if (this.contact) for (const goal of Object.values(this.contact)) goal.w *= t;
      }
      // A filtered change of pose excites loose material just once.
      const x = p.hips + p.sway - p.lean * 0.8,
        y = p.bend - p.rise - (p["R.lift"] + p["L.lift"]) * 0.2;
      if (last) {
        const dt = Math.max(1, now - last.at);
        const decay = Math.exp(-dt / 92);
        for (let k = 0; k < 2; k++) {
          const speed = dt > 160 ? 0 : Math.max(-1, Math.min(1, (((k ? y : x) - last[k]) * 23) / dt));
          this.inertia[k] = mix(speed, this.inertia[k], decay);
          const rate = (p[sides[k] + ".fore"] - last[k + 2]) / (0.38 * dt);
          this.sleeve[k] = dt > 160 ? 0 : mix(Math.min(1, Math.max(-1, rate)), this.sleeve[k], decay);
        }
      }
      this.last =
        this.run || this.previous || this.inertia.some((v) => Math.abs(v) > 0.001)
          ? { 0: x, 1: y, 2: p["R.fore"], 3: p["L.fore"], at: now }
          : null;
      if (!this.last) {
        this.inertia.fill(0);
        this.sleeve.fill(0);
      }
      return !!(this.run || this.previous);
    }
  }

  function coord(v, row, n) {
    if (row.length === 1) return v[2 * row[0] + n];
    const [a, b, c, u, w] = row;
    return v[2 * a + n] * u + v[2 * b + n] * w + v[2 * c + n] * (1 - u - w);
  }
  function mapRows(source, rows, out) {
    for (let k = 0; k < rows.length; k++) {
      out[2 * k] = coord(source, rows[k], 0);
      out[2 * k + 1] = coord(source, rows[k], 1);
    }
    return out;
  }

  function attach(core, data, atlas) {
    const ids = core.getModel().drawables.ids;
    if (data.version !== 1 || data.meshCount !== ids.length) throw Error("Incompatible joint export");
    const keys = [
      "getDrawableVertices",
      "getDrawableVertexUvs",
      "getDrawableVertexIndices",
      "getDrawableVertexCount",
      "getDrawableVertexIndexCount",
      "getDrawableOpacity",
      "getDrawableDynamicFlagIsVisible",
      "getDrawableRenderOrders",
      "getDrawableTextureIndices",
    ];
    const api = Object.fromEntries(keys.map((key) => [key, core[key].bind(core)]));
    const restore = Object.fromEntries(keys.map((key) => [key, core[key]]));
    const index = (name) => {
      const i = ids.indexOf(data.prefix + name);
      if (i < 0) throw Error("Missing joint panel " + name);
      return i;
    };
    const player = new Player(data),
      p = player.pose;
    const [, , ox, oy, units] = data.canvas,
      u = data.unit / 100;
    const [cx, cy] = data.root,
      yoke = data.yoke;
    const toX = (x) => ox + x * units,
      toY = (y) => oy - y * units;
    const buffer = [],
      groups = [],
      wings = [],
      parts = [],
      order = new Int32Array(ids.length);
    const elevated = [],
      painted = [],
      arms = {},
      moved = new Uint8Array(ids.length);
    const point = [0, 0];
    const {
      shoulder: [inner, edge],
      lift: [start, top, bottom, end],
      skirt,
      cuff,
    } = data.envelope;
    let enabled = false,
      moving = false,
      prepared = false;
    for (const [label, group] of Object.entries(data.groups))
      for (const name of group) groups[index(name)] = label;
    for (const [name, spec] of Object.entries(data.wings)) {
      const i = index(name),
        len = spec.points.length * 2;
      painted.push(i);
      if (api.getDrawableVertexCount(i) !== spec.count) throw Error("Changed wing " + name);
      wings[i] = {
        rows: spec.points,
        ends: spec.ends,
        covered: spec.covered && new Uint16Array(spec.covered),
        roll: spec.roll,
        crown: spec.crown,
        verts: new Float32Array(len),
        uv: mapRows(api.getDrawableVertexUvs(i), spec.points, new Float32Array(len)),
        indices: new Uint16Array(spec.triangles),
      };
    }
    const restCuffs = [],
      rowCount = Object.values(data.hands)[0]?.strips?.length || 2;
    const columns = 5,
      handIndices = new Uint16Array((rowCount - 1) * (columns - 1) * 6);
    for (let r = 0, pos = 0; r < rowCount - 1; r++) {
      for (let j = 0; j < columns - 1; j++) {
        const k = r * columns + j,
          next = k + columns;
        handIndices.set([k, k + 1, next, next, k + 1, next + 1], pos);
        pos += 6;
      }
    }
    const palmSize = rowCount > 2 ? columns * rowCount * 2 : 8;
    for (const a of data.arms) {
      for (const n of a.seatAtRest || []) restCuffs.push(index(n));
      const s = a.side,
        skin = index(a.skin);
      arms[s] = {
        profile: a,
        out: a.out,
        skin,
        s,
        anchors: a.anchors,
        palm: index(a.palm),
        covers: [],
        caps: painted.slice(),
      };
      const arm = arms[s];
      const palm = (parts[arm.palm] = {
        arm,
        part: "palm",
        src: skin,
        slot: arm.palm,
        rank: 20,
        verts: new Float32Array(palmSize),
        uv: new Float32Array(palmSize),
        indices: rowCount > 2 ? handIndices : new Uint16Array([0, 2, 1, 0, 3, 2]),
      });
      elevated.push(palm);
      for (const spec of a.panels) {
        const src = index(spec.src),
          slot = index(spec.slot);
        if (api.getDrawableVertexCount(src) !== spec.count) throw Error("Changed topology " + spec.src);
        const count = spec.points?.length ?? spec.count;
        if (spec.part === "cap") arm.caps.push(src);
        if (spec.part === "fore" && spec.elbowOffset != null) arm.covers.push(src);
        const item = {
          arm,
          offset: spec.elbowOffset || 0,
          seat: spec.seat || 0,
          drape: spec.drape || 0,
          covered: spec.covered && new Uint16Array(spec.covered),
          part: spec.part,
          src,
          slot,
          rank: spec.rank,
          // Cut the posed surface, not the fold. A cuff cut can leave
          // arbitrarily thin triangles across the elbow of the donor.
          surface: a.articulate && spec.seat && spec.points
            ? new Float32Array(2 * spec.count) : null,
          rows: spec.points,
          verts: new Float32Array(2 * count),
          uv: spec.points
            ? mapRows(api.getDrawableVertexUvs(src), spec.points, new Float32Array(2 * count))
            : api.getDrawableVertexUvs(src),
          indices: spec.triangles ? new Uint16Array(spec.triangles) : api.getDrawableVertexIndices(src),
        };
        parts[slot] = item;
        if (!["cap", "upper"].includes(spec.part)) elevated.push(item);
      }
    }
    elevated.sort((a, b) => a.rank - b.rank);
    for (const item of elevated) moved[item.slot] = 1;
    const under = new Int32Array(ids.length);
    function ranks() {
      const source = api.getDrawableRenderOrders();
      if (!enabled) return source;
      let z = 0;
      for (let i = 0; i < source.length; i++) under[source[i]] = i;
      for (const i of under) if (!moved[i]) order[i] = z++;
      for (const item of elevated) order[item.slot] = z++;
      return order;
    }
    function trunk(x, y) {
      const w = ease((cy - y) / (cy - yoke)),
        a = p.lean * rad * w;
      const dx = (x - cx) * (1 - w * Math.abs(p.twist)),
        dy = y - cy;
      point[0] = cx + Math.cos(a) * dx - Math.sin(a) * dy + u * (p.hips + w * p.sway);
      point[1] = cy + Math.sin(a) * dx + Math.cos(a) * dy + u * (p.bend - w * p.rise);
    }
    // Retarget a two-bone contact against the live chest, including twists and breathing.
    function solve(a, goal) {
      const v = api.getDrawableVertices(index(goal.mesh)),
        row = goal.row;
      trunk(toX(coord(v, row, 0)), toY(coord(v, row, 1)));
      let dx = point[0] - a.x,
        dy = point[1] - a.y;
      // Preserve the elbow branch even if a moving target passes through the shoulder.
      if (Math.hypot(dx, dy) < 0.001) {
        dx = 0;
        dy = 0.001;
      }
      const ux = a.ex - a.sx,
        uy = a.ey - a.sy,
        vx = a.wx - a.ex,
        vy = a.wy - a.ey;
      const b = Math.hypot(ux, uy),
        f = Math.hypot(vx, vy) * a.scale,
        r = Math.max(0.001, Math.hypot(dx, dy));
      const d = Math.min(b + f, Math.max(Math.abs(b - f) + 0.001, r));
      const along = (b * b + d * d - f * f) / (2 * d),
        h = goal.branch * Math.sqrt(Math.max(0, b * b - along * along));
      const x = (dx * along - dy * h) / r,
        y = (dy * along + dx * h) / r;
      const fit = (angle, target) =>
        angle + goal.w * Math.atan2(Math.sin(target - angle), Math.cos(target - angle));
      a.upper = fit(a.upper, Math.atan2(y, x) - Math.atan2(uy, ux));
      a.fore = fit(a.fore, Math.atan2((dy * d) / r - y, (dx * d) / r - x) - Math.atan2(vy, vx));
    }
    function prepareArm(a) {
      const v = api.getDrawableVertices(a.skin);
      const [s, e, w] = a.anchors,
        side = a.s + ".",
        sign = a.out;
      a.sx = toX(coord(v, s, 0));
      a.sy = toY(coord(v, s, 1));
      a.ex = toX(coord(v, e, 0));
      a.ey = toY(coord(v, e, 1));
      a.wx = toX(coord(v, w, 0));
      a.wy = toY(coord(v, w, 1));
      trunk(a.sx, a.sy);
      a.x = point[0];
      a.y = point[1] - u * (p[side + "lift"] + sign * p.twist * 15);
      a.upper = (p.lean - sign * p[side + "arm"]) * rad;
      a.fore = (p.lean - sign * p[side + "fore"]) * rad;
      a.covered = a.covers.some(
        (i) => api.getDrawableDynamicFlagIsVisible(i) && api.getDrawableOpacity(i) > 0.1
      );
      a.capped = a.caps.some(
        (i) => api.getDrawableDynamicFlagIsVisible(i) && api.getDrawableOpacity(i) > 0.1
      );
      a.scale = 1 - p[side + "curl"];
      if (player.contact?.[a.s]) {
        solve(a, player.contact[a.s]);
        // A transition must leave the solved pose, even for an off-axis torso.
        p[side + "arm"] = (p.lean - a.upper / rad) * sign;
        p[side + "fore"] = (p.lean - a.fore / rad) * sign;
      }
      a.conform = ease(Math.abs(a.upper - a.fore) / 1.3);
      a.elbowX = a.x + Math.cos(a.upper) * (a.ex - a.sx) - Math.sin(a.upper) * (a.ey - a.sy);
      a.elbowY = a.y + Math.sin(a.upper) * (a.ex - a.sx) + Math.cos(a.upper) * (a.ey - a.sy);
      const dx = a.wx - a.ex,
        dy = a.wy - a.ey;
      a.ax = Math.cos(a.fore) * dx - Math.sin(a.fore) * dy;
      a.ay = Math.sin(a.fore) * dx + Math.cos(a.fore) * dy;
      a.wristX = a.elbowX + a.ax * a.scale;
      a.wristY = a.elbowY + a.ay * a.scale;
      if (a.profile.articulate) {
        const dv = Math.max(0.001, Math.hypot(dx, dy)),
          delta = a.fore - a.upper;
        a.vx = dx / dv;
        a.vy = dy / dv;
        a.inside = Math.min(1, Math.max(-1, -delta / 0.75));
        a.flex = ease(Math.abs(delta) / 1.86);
        a.roll = Math.max(-1.14, Math.min(1.14, delta));
        a.recede = ease((1 - a.scale) / 0.62);
        a.lag = -sign * player.sleeve[a.s === "R" ? 0 : 1];
      }
      a.bend = -sign * p[side + "wrist"] * rad * (1 - 0.41 * (a.recede || 0));
      a.angle = Math.atan2(a.ax, -a.ay) + a.bend;
      a.turn = p[side + "turn"];
      a.hand = data.hands[player.hands[a.s]];
      a.replace = !!a.hand && a.turn >= 0.5;
      if (a.replace) hand(a, parts[a.palm]);
    }
    // Each transverse strip carries the wrist pose at its own distance from
    // the joint. The edge-on view shortens the silhouette without pinching
    // the wrist. For palm-up art the fingers unfurl from the forearm axis.
    function flexHand(a, item, angle) {
      const { strips, scale, rootWidth, edge: profile } = a.hand,
        edge = 1 - ease(2 * a.turn - 1),
        fit = a.profile.wristWidth / (scale[0] * rootWidth),
        hinge = 0.39 * a.profile.wristWidth,
        x0 = a.wristX + hinge * Math.sin(angle),
        y0 = a.wristY - hinge * Math.cos(angle);
      for (let j = 0; j < strips.length; j++) {
        const row = strips[j],
          w = row[1];
        // As the wrist points at the viewer it leads the fingertips in depth.
        const rise = row[0] * mix(1, profile[1], edge * w) * (1 - 0.35 * (a.recede || 0));
        const width = mix(fit, mix(1, profile[2], edge), w);
        const roll = profile[0] * edge * w * Math.max(0, rise - hinge * 0.5);
        const theta = angle + a.bend * w;
        const c = Math.cos(theta),
          d = Math.sin(theta);
        const x = x0 + (rise - hinge) * d;
        const y = y0 - (rise - hinge) * c;
        for (let t = 0; t < columns; t++) {
          const k = 2 * (j * columns + t),
            f = t / (columns - 1);
          const lateral = -a.out * (mix(row[2], row[5], f) * width + roll);
          item.verts[k] = (x + lateral * c - ox) / units;
          item.verts[k + 1] = (oy - y - lateral * d) / units;
          item.uv[k] = mix(row[3], row[6], f);
          item.uv[k + 1] = mix(row[4], row[7], f);
        }
      }
    }
    function hand(a, item) {
      if (a.hand.strips) return flexHand(a, item, a.angle - a.bend);
      const [width, height] = data.atlas;
      const { rect, scale, pivot } = a.hand,
        c = Math.cos(a.angle),
        d = Math.sin(a.angle);
      for (let k = 0; k < 4; k++) {
        const u0 = rect[k === 0 || k === 3 ? 0 : 2],
          v0 = rect[k < 2 ? 1 : 3];
        const dx = (u0 - pivot[0]) * scale[0] * -a.out * (0.53 + 0.47 * ease((a.turn - 0.5) * 2));
        const dy = (v0 - pivot[1]) * scale[1];
        item.uv[2 * k] = u0 / width;
        item.uv[2 * k + 1] = 1 - v0 / height;
        item.verts[2 * k] = (a.wristX + c * dx - d * dy - ox) / units;
        item.verts[2 * k + 1] = (oy - a.wristY - d * dx - c * dy) / units;
      }
    }
    // The tips of the two panels share a continuous bend for shallow angles.
    // Once the arm closes further, their overlap provides the depth ordering.
    // Project the whole result onto the foreshortened forearm axis only after
    // bending so the inside of a short, flexed sleeve cannot collapse.
    function shapeElbow(a, item, upper, dx, dy) {
      const ex = upper ? a.ex - a.sx : 0,
        ey = upper ? a.ey - a.sy : 0,
        r = item.seat,
        ux = a.vx,
        uy = a.vy,
        x = (dx - ex) / r,
        y = (dy - ey) / r;
      const along = x * ux + y * uy,
        lateral = x * uy - y * ux;
      if ((along <= -2.8 && upper) || (a.flex === 0 && a.scale === 1 && a.lag === 0)) {
        point[0] = dx;
        point[1] = dy;
        return;
      }
      if (along >= 2.8 && !upper) {
        const shift = r * along * (1 - a.scale);
        point[0] = dx - ux * shift;
        point[1] = dy - uy * shift;
        return;
      }
      const cloth = item.drape;
      let h = along, w = lateral;
      if (Math.abs(along) < 2.8) {
        const side = a.inside * lateral,
          inner = ease(0.5 + 0.5 * side),
          load = a.flex * ease(1 - Math.abs(along) / 1.65);
        // Taper the crook and preserve the volume on the opposite side.
        w -= load * (0.10 * lateral + 0.05 * a.inside) * (1 - 0.58 * cloth);
        if (cloth) {
          const bias = Math.abs(along) - 0.33 * side - 0.11 * a.lag * a.inside;
          const crease = ease(1 - Math.abs(bias - 0.55) / 0.62);
          const ridge = ease(1 - Math.abs(bias - 1.19) / 0.65);
          const pull = a.flex * cloth * (0.18 + 0.82 * inner) * ease((2.8 - Math.abs(along)) / 0.72);
          w += a.inside * pull * (0.095 * ridge - 0.109 * crease);
          h += pull * along * (0.053 * crease - 0.027 * ridge);
          // Loose material trails the rotation, never the wrist seam.
          w += 0.085 * cloth * a.lag * ease(1 - Math.abs(along - 1.36) / 1.30);
        }
      }
      const span = Math.min(2.8, 1.73 + 0.89 * Math.max(0, Math.abs(lateral) - 0.88));
      const turn = ease(0.5 + 0.5 * along / span);
      const arc = a.roll * (1 - (0.22 + 0.46 * (1 - a.scale)) * cloth);
      const theta = arc * (turn - (upper ? 0 : 1)),
        c = Math.cos(theta), d = Math.sin(theta);
      let axial = d * w + c * h, width = c * w - d * h;
      if (!upper) {
        if (axial > 0) axial *= a.scale;
      } else if (along > -1.65 && a.scale < 1) {
        const ca = Math.cos(arc), sa = Math.sin(arc);
        const projection = Math.max(0, ca * axial - sa * width) * (1 - a.scale) *
          ease((along + 1.65) / 0.8);
        axial -= ca * projection;
        width += sa * projection;
      }
      point[0] = ex + r * (ux * axial + uy * width);
      point[1] = ey + r * (uy * axial - ux * width);
    }
    function segment(item) {
      const out = item.surface || item.verts,
        a = item.arm;
      if (item.part === "palm") return out;
      const source = api.getDrawableVertices(item.src);
      if (item.rows && !item.surface) mapRows(source, item.rows, out);
      else out.set(source);
      const upper = item.part === "upper" || item.part === "cap",
        edge = item.part === "relaxed";
      const theta = upper ? a.upper : a.fore + (edge ? a.bend : 0),
        c = Math.cos(theta),
        d = Math.sin(theta);
      const sx = upper ? a.sx : edge ? a.wx : a.ex,
        sy = upper ? a.sy : edge ? a.wy : a.ey;
      const ex = upper ? a.x : edge ? a.wristX : a.elbowX,
        ey = upper ? a.y : edge ? a.wristY : a.elbowY;
      const vx = a.wx - a.ex,
        vy = a.wy - a.ey,
        shrink = (1 - a.scale) / (vx * vx + vy * vy);
      for (let k = 0; k < out.length; k += 2) {
        let dx = toX(out[k]) - sx,
          dy = toY(out[k + 1]) - sy;
        if (upper && item.src === a.skin && a.capped) {
          const axis = (dy * (a.ex - a.sx)) / (a.ey - a.sy);
          dx = mix(dx, axis, 0.54 * ease((0.42 - dy / (a.ey - a.sy)) / 0.24));
        }
        if (item.offset)
          dx -= a.conform * item.offset * ease(1 - Math.abs(toY(out[k + 1]) - a.ey) / (a.wy - a.ey));
        // Tuck the rear cap inside the forward elbow as the arm bends.
        // Leave the forearm's rounded end at full depth when foreshortening.
        if (upper && item.seat && !a.profile.articulate) {
          const rx = dx - (a.ex - a.sx),
            ry = dy - (a.ey - a.sy);
          const fold = 0.365 * a.conform * ease(0.52 + ry / (1.87 * item.seat));
          dx -= fold * rx;
          dy -= fold * ry;
        }
        if (a.profile.articulate && item.seat) {
          shapeElbow(a, item, upper, dx, dy);
          dx = point[0];
          dy = point[1];
        } else if (edge) {
          const roll = ease(2 * a.turn) * ease(dy / (u * 9));
          const center = (vx * dy) / vy;
          dx = mix(dx, center * 0.68 + dx * 0.65, roll);
          const depth = 1 - 0.36 * (a.recede || 0) * ease(dy / (u * 9));
          dy *= (1 - 0.29 * roll) * depth;
          dx -= center * 0.68 * roll * (1 - depth);
        } else if (!upper) {
          // Foreshorten only along the forearm, retaining wrist and cuff width.
          const h = Math.max(0, dx * vx + dy * vy) * shrink;
          dx -= vx * h;
          dy -= vy * h;
        }
        if (a.profile.articulate && upper) {
          // Keep the armhole with the clavicle. Let the outside roll up
          // earlier than the armpit as the elbow opens away from the torso.
          const span = a.ey - a.sy;
          if (item.drape) {
            const flex = Math.abs(Math.sin(a.upper - p.lean * rad));
            const load = item.drape * flex * ease(1 - Math.abs(dy / span - 0.26) / 0.26);
            const inner = ease(0.55 - 3 * a.out * dx / span);
            dx += a.out * load * span * (0.027 * inner - 0.011);
            dy += load * span * (0.032 * inner - 0.009);
          }
          const weight = ease((dy + 0.39 * a.out * dx + 0.21 * span) / (0.52 * span));
          const angle = mix(p.lean * rad, a.upper, 0.22 + 0.78 * weight);
          const co = weight === 1 ? c : Math.cos(angle), si = weight === 1 ? d : Math.sin(angle);
          out[k] = (ex + co * dx - si * dy - ox) / units;
          out[k + 1] = (oy - ey - si * dx - co * dy) / units;
        } else {
          out[k] = (ex + c * dx - d * dy - ox) / units;
          out[k + 1] = (oy - ey - d * dx - c * dy) / units;
        }
      }
      return item.surface ? mapRows(out, item.rows, item.verts) : out;
    }
    function legs(side, isFoot, x, y) {
      const leg = data.legs[side],
        sign = arms[side].out,
        s = side + ".";
      const step = p[s + "step"],
        q = 1 - step * 0.006;
      const tx = leg.toe[0] + sign * p[s + "travel"] * u + (x - leg.toe[0]) * q;
      const ty = leg.toe[1] - step * u + (y - leg.toe[1]) * (q + p[s + "tip"] * 0.016);
      if (isFoot) {
        point[0] = tx;
        point[1] = ty;
        return;
      }
      const knee = leg.knee[1],
        ankle = leg.ankle[1] - cuff;
      const t = ease((y - cy) / (ankle - cy));
      const w = y < knee ? ease((y - cy) / (knee - cy)) : ease((ankle - y) / (ankle - knee));
      point[0] = mix(x + u * p.hips, tx, t) + sign * u * p[s + "knee"] * w;
      point[1] = mix(y + u * p.bend, ty, t);
    }
    function surface(i) {
      if (!enabled) return api.getDrawableVertices(i);
      if (parts[i]) return segment(parts[i]);
      const source = api.getDrawableVertices(i),
        wing = wings[i],
        g = groups[i];
      const v = wing ? mapRows(source, wing.rows, wing.verts) : source;
      const out = (buffer[i] ??= new Float32Array(v.length));
      const leg = g?.startsWith("leg"),
        foot = g?.startsWith("foot");
      for (let k = 0; k < v.length; k += 2) {
        const x = toX(v[k]),
          y = toY(v[k + 1]);
        if (wing && k < wing.ends[1] * 2) {
          const a = k < wing.ends[0] * 2 ? arms.R : arms.L;
          const dx = x - a.sx,
            dy = y - a.sy,
            f = wing.roll ? wing.roll[k / 2] : 1,
            angle = mix(p.lean * rad, a.upper, f),
            co = Math.cos(angle),
            si = Math.sin(angle);
          const crown = wing.crown ? wing.crown[k / 2] * Math.sin(a.upper - p.lean * rad) ** 2 : 0;
          point[0] = a.x + co * dx - si * dy + a.out * crown * 0.23;
          point[1] = a.y + si * dx + co * dy - crown;
          if (f < 1) {
            const w = ease((Math.abs(x - cx) - inner) / (edge - inner)) * ease((y - start) / (top - start));
            point[1] += (1 - f) * (1 - w) * u * (p[a.s + ".lift"] + a.out * p.twist * 15);
          }
        } else if (leg || foot) legs(g.slice(-1), foot, x, y);
        else {
          trunk(x, y);
          if (g === "short" || g === "yoke" || g === "skirt") {
            const a = x < cx ? arms.R : arms.L;
            const weight =
              ease((Math.abs(x - cx) - inner) / (edge - inner)) *
              ease((y - start) / (top - start)) *
              ease((end - y) / (end - bottom));
            point[1] -= weight * u * (p[a.s + ".lift"] + a.out * p.twist * 15);
          }
          if (g === "skirt") {
            const tip = ease((y - cy) / skirt);
            point[0] += tip * u * (p.sway * 0.24 + (p["L.knee"] - p["R.knee"]) * 0.19);
            point[1] -= tip * u * 0.22 * p[(x < cx ? "R" : "L") + ".step"];
          }
        }
        out[k] = (point[0] - ox) / units;
        out[k + 1] = (oy - point[1]) / units;
      }
      return out;
    }
    function shown(i) {
      const item = enabled && parts[i];
      if (!item) return api.getDrawableDynamicFlagIsVisible(i);
      if ((item.part === "palm" && !item.arm.replace) || (item.part === "relaxed" && item.arm.replace))
        return false;
      if (item.arm.covered && item.part === "upper" && item.src === item.arm.skin) return false;
      return api.getDrawableDynamicFlagIsVisible(item.src);
    }
    function from(i) {
      return enabled && parts[i] ? parts[i].src : i;
    }
    core.getDrawableRenderOrders = () => {
      if (!prepared) {
        enabled =
          moving ||
          restCuffs.some((i) => api.getDrawableDynamicFlagIsVisible(i) && api.getDrawableOpacity(i) > 0.1);
        if (!enabled) return ranks();
        for (const side of sides) prepareArm(arms[side]);
        prepared = true;
      }
      return ranks();
    };
    core.getDrawableVertices = surface;
    core.getDrawableDynamicFlagIsVisible = shown;
    core.getDrawableOpacity = (i) => (enabled && parts[i] && !shown(i) ? 0 : api.getDrawableOpacity(from(i)));
    core.getDrawableTextureIndices = (i) => {
      const slot = api.getDrawableTextureIndices(from(i)); // preserve renderer color side effects
      return enabled && parts[i]?.part === "palm" ? atlas : slot;
    };
    const part = (i) => enabled && (parts[i] || wings[i]);
    core.getDrawableVertexUvs = (i) => (part(i) ? part(i).uv : api.getDrawableVertexUvs(i));
    function triangles(item) {
      if (!item.covered) return item.indices;
      const underSleeves = item.arm
        ? item.part === "upper"
          ? item.arm.capped
          : item.arm.covered
        : arms.R.covered && arms.L.covered;
      return underSleeves ? item.covered : item.indices;
    }
    core.getDrawableVertexIndices = (i) => (part(i) ? triangles(part(i)) : api.getDrawableVertexIndices(i));
    core.getDrawableVertexIndexCount = (i) =>
      part(i) ? triangles(part(i)).length : api.getDrawableVertexIndexCount(i);
    core.getDrawableVertexCount = (i) => (part(i) ? part(i).verts.length / 2 : api.getDrawableVertexCount(i));
    return {
      // In bind-canvas coordinates. Intended for tools and contact probes.
      project(x, y, group = "body") {
        if (!enabled) return [x, y];
        if (group.startsWith("leg") || group.startsWith("foot"))
          legs(group.slice(-1), group.startsWith("foot"), x, y);
        else trunk(x, y);
        return point.slice();
      },
      player,
      arms,
      touch: parts.flatMap((part, i) => (part ? [i] : [])),
      step(now, speaking, tight) {
        prepared = false;
        moving = player.tick(now, speaking, tight);
        enabled = moving;
        return moving;
      },
      destroy() {
        player.stop(0, true);
        Object.assign(core, restore);
      },
    };
  }
  // One upload-time alpha ramp per wrist, on the tightly bounded area already
  // covered by the forearm. No second hand, full-page readback or per-frame work.
  function skinAtlas(data, image) {
    const hands = Object.values(data.hands).filter((h) => h.blend);
    if (!hands.length) return image;
    const canvas = document.createElement("canvas");
    [canvas.width, canvas.height] = data.atlas;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(image, 0, 0);
    ctx.globalCompositeOperation = "destination-in";
    for (const {
      rect: [l, t, r, b],
      blend,
    } of hands) {
      const alpha = ctx.createLinearGradient(...blend);
      alpha.addColorStop(0, "transparent");
      alpha.addColorStop(1, "#fff");
      ctx.save();
      ctx.beginPath();
      ctx.rect(l, t, r - l, b - t);
      ctx.clip();
      ctx.fillStyle = alpha;
      ctx.fillRect(l, t, r - l, b - t);
      ctx.restore();
    }
    return canvas;
  }
  root.ArticulatedMotion = { attach, Player, skinAtlas };
})(globalThis);
