/* Jade r21. A fitting changes what this renderer draws, never the MOC or its animations. */
"use strict";
(() => {
  const shoes = [["auto", "Avec la tenue"], ["green", "Salomés menthe"], ["gothic", "Bottines noires"],
    ["winter", "Chaussons"], ["rose", "Ballerines roses"], ["base", "Pieds nus"]];
  const clips = [["auto", "Avec la tenue"], ["none", "Sans barrette"],
    ["daisy", "Marguerite sauge"], ["rose", "Marguerite rose"]];
  const jewels = [["drops", "Boucles rubis"], ["brooch", "Broche rubis"]];
  const layers = [["cardigan", "Gilet sauge"], ["belt", "Ceinture rubis"], ["tights", "Collants noirs"],
    ["wrap", "Cache-cœur rose"], ["ribbon", "Nœud de taille"], ["socks", "Socquettes ivoire"]];
  const tops = [["rose", "Caraco ivoire"], ["winter", "Pull crème"], ["gothic", "Haut rétro"], ["green", "Haut fleuri"], ["base", "Brassière sauge"]];
  const bottoms = [["rose", "Jupe brodée"], ["winter", "Pantalon flanelle"], ["gothic", "Jupe rétro"], ["green", "Jupe fleurie"], ["base", "Culotte sauge"]];
  const slots = [
    ["outfit", "Tenue", "avatar-outfit-selector"],
    ["shoes", "Chaussures", "avatarShoes", shoes],
    ["hair", "Coupe", "avatar-hairstyle-selector"],
    ["decoration", "Barrettes", "avatarDecoration", clips],
    ["jewels", "Bijoux", "avatarJewelry", jewels]
  ];
  const parts = [slots[0], ["top", "Hauts", null, tops], ["bottom", "Bas", null, bottoms],
    ["layers", "Détails", null, layers]];
  const preference = key => window.JadePreferences?.get(key, "auto") ?? "auto";
  const toggle = (ids, id) => ids.includes(id) ? ids.filter(other => other !== id) : [...ids, id];
  const conflicts = {cardigan:"wrap", wrap:"cardigan", belt:"ribbon", ribbon:"belt"};
  function preset(outfit) {
    return {outfit, top:outfit, bottom:outfit, layers:outfit === "winter" ? ["cardigan"] :
      outfit === "gothic" ? ["belt", "tights"] : outfit === "rose" ? ["wrap", "ribbon", "socks"] : []};
  }
  function matched(look) {
    if (!look || look.top !== look.bottom) return "";
    const expected = preset(look.top).layers;
    return expected.length === look.layers.length && expected.every(id => look.layers.includes(id)) ? look.top : "";
  }
  // 2.5 stored one combined key. From the first manual toggle on, save individual IDs.
  function jewelry() {
    const value = preference("avatarJewelry");
    if (value === "auto" || Array.isArray(value)) return value;
    return value === "none" ? [] : value === "set" ? ["drops", "brooch"] : [value];
  }
  function wornJewels(look) {
    return look.jewels === "auto" ? (look.outfit === "gothic" ? ["drops", "brooch"] : []) : look.jewels;
  }
  let temporary = null;
  function garments(id) {
    if (id === "local") return temporary || preset("local");
    const saved = window.JadePreferences?.get("avatarGarments");
    return saved?.outfit === id ? saved : preset(id);
  }
  function fitKey(look) {
    const gems = look.jewels === "auto" ? "auto" : [...look.jewels].sort().join(",");
    const parts = [look.outfit, look.top, look.bottom, [...look.layers].sort(), look.shoes, gems];
    if (look.decoration) parts.push(look.decoration);
    return parts.join("/");
  }
  function fitting(key) {
    if (typeof key !== "string") return null;
    const fields = key.split("/");
    if (fields.length !== 6 && fields.length !== 7) return null;
    const [outfit, top, bottom, extras, shoe, gems, decoration] = fields;
    const available = window.JadeAvatar.outfits.map(x => x.id);
    const valid = (keys, items) => new Set(keys).size === keys.length &&
      keys.every(id => items.some(entry => entry[0] === id));
    const fit = {outfit, top, bottom, layers:extras ? extras.split(",") : []};
    const selected = gems ? gems.split(",") : [];
    if (![outfit, top, bottom].every(id => available.includes(id)) ||
        (outfit === "local" && top !== "local" && bottom !== "local") ||
        !valid(fit.layers, layers) || fit.layers.some(x => fit.layers.includes(conflicts[x])) ||
        !valid([shoe], shoes) || (decoration !== undefined && !valid([decoration], clips)) ||
        (gems !== "auto" && !valid(selected, jewels))) return null;
    return {fit, shoes:shoe, decoration, jewels:gems === "auto" ? "auto" : selected};
  }
  function startLocal(section) {
    if (typeof section === "object" && section) { temporary = section; return; }
    const current = garments(window.JadeAvatar.outfit);
    temporary = section === "top" || section === "bottom" ? {...current, [section]:"local"} : preset("local");
  }
  function wearPiece(section, id) {
    const current = garments(window.JadeAvatar.outfit);
    const next = {...current, [section]:section === "layers" ? toggle(current.layers, id).filter(x => x !== conflicts[id]) : id};
    if (next.top === "local" || next.bottom === "local") {
      temporary = next;
    } else {
      if (next.outfit === "local") next.outfit = "base";
      window.JadeAvatar.setOutfit(next.outfit, next);
    }
    adapter.sync();
  }

  // UV bounds of the mesh, independent of atlas packing. Cubism V points up.
  function bounds(uv) {
    let l = 1, r = 0, b = 1, t = 0;
    for (let k = 0; k < uv.length; k += 2) {
      l = Math.min(l, uv[k]); r = Math.max(r, uv[k]);
      b = Math.min(b, uv[k+1]); t = Math.max(t, uv[k+1]);
    }
    return {l, r, b, t};
  }

  // The original waffle knit and flannel stop behind the cardigan. Refit their
  // outside columns once in UV space, then keep the live Cubism displacements.
  function offset(name, x, y) {
    const ramp = v => Math.max(0, Math.min(1, v));
    // Tuck just the wrap's armholes inside the open cardigan. The front
    // opening, belt and centre of the ribbing stay on their original mesh.
    if (name === "wrap") {
      const dx = x - .5;
      return -Math.sign(dx) * 36 * ramp((Math.abs(dx) - .24) / .16) * ramp((.6 - y) / .2);
    }
    if (name === "cami") return -92 * (x - .5) * ramp((y - .70) / .23);
    if (name === "shirt") {
      const dx = x - .515;
      const gain = Math.min(1, y * 5.7) * (114 + 57 * Math.max(0, 1 - Math.abs(y - .52) * 3.3));
      return Math.sign(dx) * ramp((Math.abs(dx) - .08) / .23) * gain;
    }
    if (name === "waist") {
      const dx = x - .51;
      // Ease the waistband into the first row of both trouser legs.
      const gain = 12 + 71 * (1 - Math.cos(Math.PI * ramp(y / .85)));
      return Math.sign(dx) * gain * ramp((Math.abs(dx) - .07) / (.30 + .10 * y));
    }
    const left = name === "left";
    // Taper off as the painted flannel widens below the yoke.
    const flare = Math.max(0, y - .095);
    const gain = Math.max(0, 149 - 206 * y - flare * (1040 + 6810 * flare));
    return (left ? -1 : 1) * gain * ramp(((left ? 1 - x : x) - .115) / (.43 + y));
  }

  // Match Android TorsoInertia in drawing pixels. Bind once to the bare Core
  // geometry, before hooking getDrawableVertices. The same vertex follows the
  // body even if the green top is currently hidden by the dressing.
  function torsoMotion(core, ids, units, torso, vertices) {
    const rest = vertices(torso);
    let pivot = 0, best = Infinity;
    for (let k = 0; k < rest.length; k += 2) {
      const distance = rest[k]**2 + (rest[k+1] - 980*units)**2;
      if (distance < best) { best = distance; pivot = k; }
    }
    const restX = rest[pivot], restY = rest[pivot+1];
    let x = 0, y = 0, springX = 0, springY = 0, vx = 0, vy = 0;
    let slowX, slowY, last = null, follow = 0;
    const buffers = new Map(), value = id => core.getParameterValueById(id);
    function step(now, dx, dy, shakeX = 0, shakeY = 0) {
      const elapsed = last === null ? 0 : (now - last) / 1000;
      last = now;
      if (elapsed < 0 || elapsed > 1) {
        x = y = springX = springY = vx = vy = 0;
        slowX = slowY = undefined;
        return;
      }
      if (!(elapsed > 0)) return;
      const dt = Math.min(.08, elapsed);
      const body = value("ParamBodyAngleX"), roll = value("ParamBodyAngleZ");
      const yaw = value("ParamAngleX") - 30*shakeX, pitch = value("ParamAngleY") - 26*shakeY;
      const sway = 32*value("ParamJadeWeightShift") + 1.6*(body + roll) + 1.55*yaw;
      const rise = 1.95*pitch - 30*value("ParamJadeIdleLean");
      slowX ??= sway;
      slowY ??= rise;
      const blend = 1 - Math.exp(-5*dt);
      slowX += (sway - slowX)*blend;
      slowY += (rise - slowY)*blend;
      const breath = value("ParamBreath");
      const lift = breath > 0 ? 46*(Math.max(.08, Math.min(.65, breath)) - .35) : 0;
      const tx = slowX - sway - 34*dx*(2 - Math.abs(dx));
      const ty = slowY - rise + lift + 45*dy*(2 - Math.abs(dy));
      const steps = Math.ceil(dt * 120), h = dt / steps;
      for (let i = 0; i < steps; i++) {
        vx += ((tx - springX)*400 - 14*vx)*h;
        vy += ((ty - springY)*441 - 15*vy)*h;
        springX += vx*h;
        springY += vy*h;
      }
      x = 34*Math.tanh(springX/34);
      y = 44*Math.tanh(springY/44);
    }
    function surface(i, v) {
      if (!follow || (!x && !y) || buffers.get(i) === null) return v;
      const posed = vertices(torso);
      const ox = posed[pivot] - restX, oy = posed[pivot+1] - restY;
      if (!buffers.has(i)) {
        buffers.set(i, null);
        if (/HAIR|BOB|ARM|SLEEVE|MANCHE|PUFF|SKIRT|_JUPE|_BARRETTE|_NECK(_SKIN)?$/.test(ids[i])) return v;
        for (let k = 0; k < v.length; k += 2) {
          if (Math.abs((v[k]-ox)/units) < 400 && Math.abs((v[k+1]-oy)/units - 980) < 390) {
            buffers.set(i, new Float32Array(v.length));
            break;
          }
        }
      }
      const out = buffers.get(i);
      if (!out) return v;
      for (let k = 0; k < v.length; k += 2) {
        const side = Math.abs((v[k]-ox)/units), height = Math.abs(980 - (v[k+1]-oy)/units);
        let w = 0;
        if (side < 322 && height < 260) {
          const edge = Math.min(1, (322-side)/180), vertical = Math.min(1, (260-height)/207);
          const middle = Math.min(1, side/138);
          w = units * follow * vertical*vertical*(3 - 2*vertical) * edge*edge*(3 - 2*edge)
            * (.91 + .09*middle*middle);
        }
        out[k] = v[k] + x*w;
        out[k+1] = v[k+1] + y*w;
      }
      return out;
    }
    return {step, surface, material(gain) { follow = gain; }};
  }

  function bind(core, outfit, renderer, privateAtlas) {
    const ids = core.getModel?.()?.drawables?.ids;
    const methods = ["getDrawableOpacity", "getDrawableDynamicFlagIsVisible", "getDrawableRenderOrders",
      "getDrawableVertexUvs", "getDrawableVertices", "getDrawableTextureIndices"];
    if (!ids || methods.some(key => typeof core[key] !== "function")) return null;
    const original = Object.fromEntries(methods.map(key => [key, core[key]]));
    const index = name => ids.indexOf("JAD_R21_" + name);
    const pair = name => [index(name + "_L"), index(name + "_R")];
    const legs = pair("BARE_LEG"), tights = pair("NOIR_TIGHTS"), pants = pair("HIVER_FLANELLE");
    const feet = pair("BARE_FOOT"), flats = pair("GREEN_SHOE"), boots = pair("NOIR_BOOT");
    const slippers = pair("HIVER_CHAUSSON"), drops = pair("NOIR_DROP"), brooch = index("NOIR_BROOCH");
    const upper = [index("BASE_BRA"), ...pair("BASE_STRAP")], waist = index("BASE_WAIST");
    const neck = index("BASE_NECKLINE"), brief = index("BASE_BRIEF"), torso = index("RESTORED_TORSO");
    const bodice = index("NOIR_BODICE"), belt = index("NOIR_BELT"), puff = pair("NOIR_PUFF");
    const skirt = index("RESTORED_SKIRT"), black = index("NOIR_SKIRT");
    const shirt = index("HIVER_GAUFRE"), band = index("HIVER_RUBAN");
    const sleeves = pair("HIVER_MANCHE"), knit = index("HIVER_MAILLE");
    const cardigan = [knit, ...sleeves, ...pair("HIVER_REVERS")];
    const reserve = pair("HIVER_RESERVE");
    const camisole = index("ROSE_CARACO"), embroidered = index("ROSE_JUPE");
    const wrap = [index("ROSE_CACHECOEUR"), ...pair("ROSE_MANCHE")];
    const ribbon = [index("ROSE_CEINTURE"), index("ROSE_NOEUD"), ...pair("ROSE_LIEN")];
    const socks = pair("ROSE_SOCQUETTE"), ballerinas = pair("ROSE_BALLERINE");
    const sockBacks = pair("ROSE_SOCQUETTE_DOS");
    const waistTie = [index("HIVER_NOEUD"), ...pair("HIVER_LIEN")];
    if ([...legs, ...tights, ...pants, ...feet, ...flats, ...boots, ...slippers, ...drops, brooch,
      ...upper, waist, neck, brief, torso, bodice, belt, ...puff, skirt, black, shirt, ...cardigan,
      band, ...waistTie, ...reserve, camisole, embroidered, ...wrap, ...ribbon, ...socks, ...sockBacks, ...ballerinas].some(i => i < 0)) return null;

    const units = core.getCanvasWidth() / 3840;
    const motion = torsoMotion(core, ids, units, torso, original.getDrawableVertices.bind(core));
    const trim = new Map(), points = new Map(), shifts = new Map();
    const gem = bounds(core.getDrawableVertexUvs(drops[0]));
    for (const [i, name] of [[wrap[0], "wrap"], [shirt, "shirt"], [camisole, "cami"], [band, "waist"], [pants[0], "left"], [pants[1], "right"]]) {
      const uv = core.getDrawableVertexUvs(i), {l, r, b, t} = bounds(uv);
      const delta = new Float32Array(uv.length);
      for (let k = 0; k < uv.length; k += 2) {
        const x = (uv[k]-l)/(r-l), y = (t-uv[k+1])/(t-b);
        delta[k] = units * offset(name, x, y);
        if (i === shirt) delta[k+1] = -units * Math.max(0, (y - .7) / .3) * (63 - 116*(x-.5)**2);
        if (i === band) delta[k+1] = -units * Math.max(0, 32 - y * 150);
      }
      shifts.set(i, delta);
      points.set(i, new Float32Array(uv.length));
    }
    // The neckline has a second ruby painted under the detachable brooch.
    // Pinch the two tiny mesh columns into their shared, animated centre seam
    // when the pin is off. Moving UVs alone still leaves a sliver of red.
    const tuck = [], unbelted = core.getDrawableVertexUvs(bodice).slice();
    points.set(bodice, new Float32Array(unbelted.length));
    const box = bounds(unbelted);
    for (let k = 2; k < unbelted.length-2; k += 2) {
      const x = (unbelted[k]-box.l)/(box.r-box.l), y = (box.t-unbelted[k+1])/(box.t-box.b);
      if (Math.abs(x-.5) < .01 && y > .33 && y < .53 &&
          unbelted[k-1] === unbelted[k+1] && unbelted[k+1] === unbelted[k+3]) tuck.push(k);
    }
    for (let k = 1; k < unbelted.length; k += 2) {
      const y = (box.t-unbelted[k])/(box.t-box.b);
      if (y > .82) unbelted[k] = box.t - (box.t-box.b)*(.82 + (y-.82)*.32);
    }
    for (const i of [...slippers, ...feet, brooch]) {
      const uv = core.getDrawableVertexUvs(i).slice();
      points.set(i, new Float32Array(uv.length));
      if (feet.includes(i)) continue;
      const {l, r, b, t} = bounds(uv);
      for (let k = 0; k < uv.length; k += 2) {
        const x = (uv[k] - l) / (r - l), y = (t - uv[k+1]) / (t - b);
        if (i === brooch) {
          uv[k] = gem.l + (gem.r - gem.l) * Math.max(0, Math.min(1, .5 + (x - .5) * 2.1));
          uv[k+1] = gem.t - (gem.t - gem.b) * y;
        } else {
          // The top of the original slipper includes the last band of plaid.
          uv[k+1] = t - (t - b) * (.265 + .735 * y);
        }
      }
      trim.set(i, uv);
    }
    const mask = new Int8Array(ids.length), privatePanel = new Uint8Array(ids.length);
    const order = new Int32Array(ids.length);
    let sock, shoePair, openFlats, ankle, cuff, pin, low, fit, tunic, hide, footwear, tint, shading, previous, coverWaist;
    const show = (indices, on) => { for (const i of indices) mask[i] = +on; };
    function sync() {
      const current = garments(outfit.id), {top, bottom, layers} = current;
      const shoe = preference("avatarShoes");
      const gems = wornJewels({...current, jewels:jewelry()});
      const key = JSON.stringify([current, shoe, gems]);
      if (key === previous) return;
      previous = key;
      footwear = shoe === "auto" ? current.outfit === "local" ? "base" : current.outfit : shoe;
      const retro = top === "gothic", flannel = bottom === "winter", dark = bottom === "gothic";
      const bra = top === "base" || top === "local", shorts = bottom === "base" || bottom === "local";
      const stockings = layers.includes("tights");
      sock = layers.includes("socks");
      shoePair = footwear === "winter" ? slippers : footwear === "green" ? flats :
        footwear === "gothic" ? boots : footwear === "rose" ? ballerinas : null;
      openFlats = shoePair === flats && (sock || stockings);
      const wrapped = layers.includes("wrap"), bow = layers.includes("ribbon");
      const originalHose = stockings && !sock && dark && footwear === "gothic";
      const buckle = layers.includes("belt"), stone = gems.includes("brooch");
      tunic = layers.includes("cardigan");
      motion.material(tunic || wrapped ? .84 : bra ? 1 : top === "winter" ? .89 : .94);
      fit = !tunic;
      coverWaist = !shorts && (bra || (top === "winter" && !flannel));
      ankle = footwear === "winter" && !flannel;
      cuff = flannel;
      pin = !retro && stone;
      low = pin && bra;
      tint = stockings && !originalHose;
      hide = (stone ? 0 : 1) | (buckle ? 0 : 2);
      mask.fill(-1);
      mask[neck] = +(top !== "green");
      mask[waist] = +(coverWaist || shorts);
      show(upper, bra);
      mask[torso] = +(top === "green");
      mask[bodice] = +retro;
      show(puff, retro && !tunic && !wrapped);
      mask[camisole] = +(top === "rose");
      mask[embroidered] = +(bottom === "rose");
      // The outer knit encloses both arms. Keep the wrap's crossed front under it.
      show(wrap, wrapped && !tunic);
      mask[wrap[0]] = +wrapped;
      show(ribbon, bow);
      show(socks, sock);
      show(sockBacks, sock);
      show(ballerinas, shoePair === ballerinas);
      mask[shirt] = +(top === "winter");
      show(cardigan, tunic);
      mask[brief] = +shorts;
      mask[skirt] = +(bottom === "green");
      mask[black] = +dark;
      mask[belt] = +buckle;
      show(pants, flannel);
      // The plaid yoke fills the gap from the waistband to the two pant legs.
      mask[band] = +flannel;
      show(waistTie, flannel && !bow && !buckle);
      show(reserve, flannel && tunic);
      show(legs, !flannel && !originalHose);
      show(tights, originalHose);
      show(feet, !sock && (!shoePair || ankle || shoePair === ballerinas || openFlats));
      show(slippers, footwear === "winter");
      show(flats, footwear === "green");
      show(boots, footwear === "gothic");
      show(drops, gems.includes("drops"));
      mask[brooch] = +stone;
      privatePanel.fill(0);
      if (outfit.id === "local") {
        if (top === "local") for (const i of [...upper, neck]) privatePanel[i] = 1;
        if (bottom === "local") for (const i of [brief, waist, ...legs]) privatePanel[i] = 1;
      }
    }
    sync();
    const visible = original.getDrawableDynamicFlagIsVisible.bind(core);
    const opacity = original.getDrawableOpacity.bind(core);
    core.getDrawableDynamicFlagIsVisible = i => mask[i] < 0 ? visible(i) : mask[i] === 1;
    core.getDrawableOpacity = i => mask[i] < 0 ? opacity(i) : mask[i];
    // Outside the original skirt/boot pairing the short tights mesh lacks thighs
    // and ankles. Apply the knit colour to the continuous limbs in the draw pass.
    const color = renderer?.getModelColor;
    core.getDrawableTextureIndices = i => {
      shading = tint && (legs.includes(i) || feet.includes(i));
      // The flat's original panel includes painted skin. Use its open version
      // at the same UVs on the sock page when layering hosiery underneath.
      if (openFlats && flats.includes(i)) return original.getDrawableTextureIndices.call(core, socks[0]);
      return privatePanel[i] ? privateAtlas : original.getDrawableTextureIndices.call(core, i);
    };
    if (color) renderer.getModelColor = () => {
      const c = color.call(renderer);
      if (shading) { c.R *= .31; c.G *= .295; c.B *= .35; }
      return c;
    };
    // Insert after the whole pair. Exchanging ranks would move a shoe behind
    // the foot it covers. Winter and base use opposite left/right conventions.
    function above(pair, last) {
      for (const front of pair) {
        const from = order[front];
        if (from >= last) continue;
        for (let i = 0; i < order.length; i++)
          if (order[i] > from && order[i] <= last) order[i]--;
        order[front] = last;
      }
    }
    const lastOf = pair => Math.max(order[pair[0]], order[pair[1]]);
    core.getDrawableRenderOrders = () => {
      const source = original.getDrawableRenderOrders.call(core);
      if (source.length !== order.length) return source;
      order.set(source);
      const under = sock ? socks : feet;
      if (shoePair) above(shoePair, lastOf(under));
      if (cuff) above(pants, lastOf(shoePair || under));
      if (coverWaist) {
        // Put the waist behind the skirt without moving the skirt in front of the hands.
        const first = Math.min(order[embroidered], order[skirt], order[black]);
        if (order[waist] > first) {
          for (let i = 0; i < order.length; i++) if (i !== waist && order[i] >= first && order[i] < order[waist]) order[i]++;
          order[waist] = first;
        }
      }
      if (tunic) above(sleeves, order[torso]);
      return order;
    };
    core.getDrawableVertexUvs = i => i === bodice && (hide & 2) ? unbelted :
      ((pin && i === brooch) || (ankle && slippers.includes(i))) ? trim.get(i) : original.getDrawableVertexUvs.call(core, i);
    const fitted = i => {
      const v = original.getDrawableVertices.call(core, i);
      if (i === bodice && (hide & 1)) {
        const out = points.get(i);
        out.set(v);
        for (const k of tuck) {
          out[k-2] = out[k+2] = v[k];
          out[k-1] = out[k+3] = v[k+1];
        }
        return out;
      }
      if (shifts.has(i) && (i === wrap[0] ? tunic : fit && (i !== camisole || cuff))) {
        const out = points.get(i), delta = shifts.get(i);
        for (let k = 0; k < v.length; k++) out[k] = v[k] + delta[k];
        return out;
      }
      if (!(low && i === brooch) && !(ankle && slippers.includes(i)) && !((ankle || openFlats) && feet.includes(i))) return v;
      const out = points.get(i), foot = feet.includes(i), center = i === slippers[0] ? 1725 : 2085;
      for (let k = 0; k < v.length; k += 2) {
        out[k] = v[k];
        if (i === brooch) out[k+1] = v[k+1] - 190 * units;
        else if (foot) out[k+1] = Math.max(v[k+1], (2500 - 4580) * units);
        else {
          const side = (1920 + v[k] / units - center) / 151;
          const weight = Math.max(0, (2306 + v[k+1] / units) / 415);
          out[k+1] = v[k+1] - (98 + 60 * side * side) * weight * units;
        }
      }
      return out;
    };
    core.getDrawableVertices = i => motion.surface(i, fitted(i));
    return {sync, step:motion.step, destroy() {
      Object.assign(core, original);
      if (color) renderer.getModelColor = color;
    }};
  }

  const byId = id => document.getElementById(id);
  const root = byId("dressing-controls"), room = root?.closest(".room"), shell = root?.closest(".shell");
  let slot = slots[0], open = false, mode = "", signature = "", adapter = null;
  let hanger, rail, tray, strip, label, collapse, offer, hint, sections;
  let proposing = false, proposal = null, lastView = "", part = parts[0];
  const multiple = name => name === "jewels" || name === "layers";
  function wardrobe() {
    const avatar = window.JadeAvatar;
    if (!adapter || !avatar?.outfit || !avatar.hairstyle) return undefined;
    const local = avatar.outfits.some(item => item.id === "local");
    return {...garments(avatar.outfit), hair:avatar.hairstyle, shoes:preference("avatarShoes"),
      jewels:jewelry(), decoration:preference("avatarDecoration"), local, section:open ? slot[0] : "",
      proposal:proposal ? [proposal.slot, proposal.id] : null};
  }
  function selected(look, name) {
    if (!look) return [];
    if (name === "jewels") return wornJewels(look);
    if (name === "layers") return look.layers;
    return [name === "outfit" ? matched(look) : look[name]];
  }
  function reportChange() {
    const look = wardrobe();
    if (proposal && (room.dataset.room !== "dressing" || !look || (proposal.id === "local" && !look.local)
        || (proposal.active !== selected(look, proposal.slot).includes(proposal.id)))) {
      proposal = null;
      if (look) look.proposal = null;
    }
    const key = JSON.stringify(look);
    if (key !== lastView) {
      lastView = key;
      document.dispatchEvent(new Event("jade-wardrobe"));
    }
  }
  const svgNS = "http://www.w3.org/2000/svg";
  function button(icon, title, action, caption = false) {
    const b = document.createElement("button"), svg = document.createElementNS(svgNS, "svg");
    const use = document.createElementNS(svgNS, "use");
    use.setAttribute("href", "/assets/dressing.svg#" + icon);
    svg.setAttribute("viewBox", "0 0 48 48");
    svg.setAttribute("aria-hidden", "true");
    svg.append(use);
    b.type = "button";
    b.append(svg);
    b.title = title;
    b.setAttribute("aria-label", title);
    if (caption) b.append(document.createTextNode(title));
    b.addEventListener("click", action);
    return b;
  }

  function expand(show) {
    open = show;
    refresh();
    (show ? rail.querySelector('[aria-pressed="true"]') : hanger)?.focus({preventScroll:true});
  }

  function choose(id, title) {
    const name = slot[0];
    if (proposing) {
      proposing = false;
      const active = selected(wardrobe(), name).includes(id);
      proposal = {slot:name, id, title, active};
      refresh();
      return;
    }
    proposal = null;
    if (id === "local") {
      const selector = byId(slots[0][2]);
      selector.value = id;
      if (selector.value === id) selector.dispatchEvent(new CustomEvent("change", {detail:{section:name}}));
    } else if (parts.includes(slot) && slot !== slots[0]) {
      wearPiece(name, id);
      document.dispatchEvent(new Event("jade-garments"));
    } else if (slot[3]) {
      window.JadePreferences?.set(slot[2], name === "jewels" ? toggle(wornJewels(wardrobe()), id) : id);
      adapter.sync();
    } else {
      const selector = byId(slot[2]);
      selector.value = id;
      if (selector.value === id) selector.dispatchEvent(new Event("change", {bubbles:true}));
    }
    refresh();
  }

  function refresh() {
    if (!room) return;
    const full = shell.classList.contains("is-room-only");
    const enabled = adapter && room.dataset.room === "dressing" && room.dataset.arActive !== "true" &&
      (full || shell.dataset.view === "home") && window.JadeAvatar?.outfits?.length;
    const next = enabled ? (full ? "full" : "home") : "";
    if (next !== mode) {
      open = next === "full";
      if (!next) slot = part = slots[0];
      mode = next;
    }
    root.hidden = !enabled;
    hanger.hidden = open;
    hanger.setAttribute("aria-expanded", String(open));
    rail.hidden = tray.hidden = !open;
    const clothing = parts.includes(slot);
    sections.hidden = !clothing;
    const previous = room.dataset.fitting;
    if (open) room.dataset.fitting = slot[0];
    else if (previous) delete room.dataset.fitting;
    if (previous !== room.dataset.fitting) window.JadeAvatar?.resize?.();
    if (!open) proposing = false;
    reportChange();
    if (!open) return;
    const [name, , key, items] = slot;
    const select = items ? null : byId(key);
    const look = wardrobe();
    const options = !items ? Array.from(select.options).filter(o => o.value).map(o => [o.value, o.textContent])
      : look.local && (name === "top" || name === "bottom")
        ? [...items, ["local", name === "top" ? "Haut Local" : "Bas Local"]] : items;
    const current = selected(look, name);
    const loading = clothing && byId(slots[0][2])?.getAttribute("aria-busy") === "true";
    const nextSignature = [name, ...options.map(([id]) => id)].join("/");
    if (signature !== nextSignature) {
      signature = nextSignature;
      strip.replaceChildren(...options.map(([id, title]) => {
        const icon = id === "auto" ? "hanger" : id === "local" ? "outfit_local"
          : (name + "_" + id).replaceAll("-", "_");
        const item = button(icon, title, () => choose(id, title));
        item.dataset.item = id;
        return item;
      }));
      rail.querySelectorAll("button").forEach((el, i) => el.setAttribute("aria-pressed",
        String(i === 0 ? clothing : slots[i] === slot)));
      sections.querySelectorAll("button").forEach((el, i) => el.setAttribute("aria-pressed", String(parts[i] === slot)));
      strip.setAttribute("aria-label", slot[1]);
    }
    const picked = options.filter(([id]) => current.includes(id)).map(([, title]) => title);
    const title = name === "layers" ? (picked.map(s => s.split(" ")[0]).join(" · ") || "Sans accessoires")
      : name === "jewels" && picked.length === 2 ? "Boucles et broche"
      : picked[0] || (name === "jewels" ? "Sans bijoux" : "Tenue personnalisée");
    const heading = proposing ? "Choisis une pièce" : loading ? "Chargement…" : title;
    const remove = proposal && multiple(proposal.slot) && proposal.active;
    const note = proposing ? "Annuler la proposition ×" : proposal
      ? (remove ? "Retirer · " : "Proposé · ") + proposal.title + " ×" : "♡ Proposer à Jade";
    if (label.textContent !== heading) label.textContent = heading;
    if (hint.textContent !== note) hint.textContent = note;
    offer.setAttribute("aria-label", proposal ? "Retirer la proposition « " + proposal.title + " »" :
      proposing ? "Annuler la proposition" : "Proposer à Jade");
    offer.setAttribute("aria-pressed", String(proposing || Boolean(proposal)));
    for (const b of strip.children) {
      const active = current.includes(b.dataset.item);
      const shown = proposal?.slot === name && proposal.id === b.dataset.item;
      b.classList.toggle("suggested", shown);
      const verb = multiple(name) ? (active ? "Retirer " : "Ajouter ") : "";
      b.setAttribute("aria-label", (proposing ? "Proposer · " : "") + verb + b.title + (shown ? ", proposé à Jade" : ""));
      if (b.getAttribute("aria-pressed") !== String(active)) {
        b.setAttribute("aria-pressed", String(active));
        if (active) strip.scrollLeft = b.offsetLeft + (b.offsetWidth - strip.clientWidth) / 2;
      }
    }
  }

  // The card and rail supply the real safe area, including device cutouts and font scaling.
  function camera(layout) {
    if (!open || !layout) return null;
    const a = rail.getBoundingClientRect(), b = tray.getBoundingClientRect();
    const {canvas, cssX, cssY} = layout;
    const wide = a.left < b.left + 2;
    const l = wide ? (b.right - canvas.left + 5) / cssX : layout.left + 4;
    const r = wide ? layout.left + layout.width - 80 : (a.left - canvas.left - 4) / cssX;
    const top = layout.top + (wide ? 8 : 54);
    const end = wide ? layout.top + layout.height - 6 : (b.top - canvas.top - 4) / cssY;
    const w = Math.max(50, r - l), h = Math.max(60, end - top);
    const feet = slot[0] === "shoes", head = ["hair", "jewels", "decoration"].includes(slot[0]);
    const scale = feet ? Math.min(w / 1250, h / 1840)
      : Math.min(w / (head ? 1410 : 1910), h / (head ? 2140 : 4910));
    const y = feet ? end - 2410 * scale : head ? top + 2550 * scale + Math.max(0, h - scale * 2140) * .24
      : end - 2370 * scale;
    return {x:(l+r)/2 + 20*scale, y, scale};
  }

  window.JadeDressing = {
    get ready() { return Boolean(adapter); },
    selection: () => adapter && window.JadeAvatar?.outfit ? matched(garments(window.JadeAvatar.outfit)) : null,
    startLocal, fitting, fitKey, dropLocal() { temporary = null; },
    motion(now, dx, dy, sx, sy) { adapter?.step(now, dx, dy, sx, sy); },
    connect(core, outfit, renderer, privateAtlas) {
      adapter = bind(core, outfit, renderer, privateAtlas);
      return () => { adapter?.destroy(); adapter = null; refresh(); };
    },
    sync: () => adapter?.sync(), refresh, camera, wardrobe
  };
  if (!room) return;
  hanger = button("hanger", "Ouvrir le dressing", () => expand(true));
  hanger.className = "dressing-hanger";
  rail = document.createElement("div");
  rail.className = "dressing-rail";
  rail.setAttribute("role", "group");
  rail.setAttribute("aria-label", "Essayages");
  for (const entry of slots) {
    rail.append(button("tab_" + entry[0], entry[1], () => { slot = entry === slots[0] ? part : entry; refresh(); }, true));
  }
  tray = document.createElement("div");
  tray.className = "dressing-tray";
  label = document.createElement("strong");
  hint = document.createElement("span");
  hint.setAttribute("role", "status");
  offer = document.createElement("button");
  offer.type = "button";
  offer.className = "dressing-offer";
  offer.append(label, hint);
  offer.addEventListener("click", () => {
    proposing = !proposing && !proposal;
    proposal = null;
    refresh();
  });
  collapse = button("fold", "Ranger le dressing", () => expand(false));
  collapse.className = "dressing-fold";
  strip = document.createElement("div");
  strip.className = "dressing-strip";
  strip.setAttribute("role", "group");
  sections = document.createElement("div");
  sections.className = "dressing-sections";
  sections.setAttribute("role", "group");
  sections.setAttribute("aria-label", "Composer la tenue");
  for (const entry of parts) {
    const b = document.createElement("button");
    b.type = "button";
    b.dataset.section = entry[0];
    b.textContent = entry === slots[0] ? "Ensembles" : entry[1];
    b.addEventListener("click", () => { slot = part = entry; refresh(); });
    sections.append(b);
  }
  tray.append(offer, collapse, sections, strip);
  new ResizeObserver(() => { if (open) window.JadeAvatar?.resize?.(); }).observe(tray);
  root.append(hanger, rail, tray);
  room.addEventListener("jade-room-changed", refresh);
  room.addEventListener("jade-ar-changed", refresh);
  room.addEventListener("jade-avatar-state", refresh);
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && open && !document.fullscreenElement) {
      event.preventDefault();
      expand(false);
    }
  });
  refresh();
})();
