/* Jade r21. A fitting changes what this renderer draws, never the MOC or its animations. */
"use strict";
(() => {
  const shoes = [["auto", "Avec la tenue"], ["green", "Salomés menthe"], ["gothic", "Bottines noires"],
    ["winter", "Chaussons"], ["base", "Pieds nus"]];
  const jewels = [["auto", "Avec la tenue"], ["none", "Sans bijoux"], ["drops", "Boucles rubis"],
    ["brooch", "Broche rubis"], ["set", "Parure rubis"]];
  const slots = [
    ["outfit", "Tenue", "avatar-outfit-selector"],
    ["shoes", "Chaussures", "avatarShoes", shoes],
    ["hair", "Coupe", "avatar-hairstyle-selector"],
    ["jewels", "Bijoux", "avatarJewelry", jewels]
  ];
  const preference = key => window.JadePreferences?.get(key, "auto") ?? "auto";

  // UV bounds of the mesh, independent of atlas packing. Cubism V points up.
  function bounds(uv) {
    let l = 1, r = 0, b = 1, t = 0;
    for (let k = 0; k < uv.length; k += 2) {
      l = Math.min(l, uv[k]); r = Math.max(r, uv[k]);
      b = Math.min(b, uv[k+1]); t = Math.max(t, uv[k+1]);
    }
    return {l, r, b, t};
  }

  function bind(core, outfit) {
    const ids = core.getModel?.()?.drawables?.ids;
    const methods = ["getDrawableOpacity", "getDrawableDynamicFlagIsVisible", "getDrawableRenderOrders",
      "getDrawableVertexUvs", "getDrawableVertices"];
    if (!ids || methods.some(key => typeof core[key] !== "function")) return null;
    const original = Object.fromEntries(methods.map(key => [key, core[key]]));
    const index = name => ids.indexOf("JAD_R21_" + name);
    const pair = name => [index(name + "_L"), index(name + "_R")];
    const legs = pair("BARE_LEG"), tights = pair("NOIR_TIGHTS"), pants = pair("HIVER_FLANELLE");
    const feet = pair("BARE_FOOT"), flats = pair("GREEN_SHOE"), boots = pair("NOIR_BOOT");
    const slippers = pair("HIVER_CHAUSSON"), drops = pair("NOIR_DROP"), brooch = index("NOIR_BROOCH");
    if ([...legs, ...tights, ...pants, ...feet, ...flats, ...boots, ...slippers, ...drops, brooch]
      .some(i => i < 0)) return null;

    // The dark lace belongs to the retro neckline. Pin the matching ruby on other tops.
    const trim = new Map(), points = new Map();
    const gem = bounds(core.getDrawableVertexUvs(drops[0]));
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
    const units = core.getCanvasWidth() / 3840;
    const mask = new Int8Array(ids.length);
    const order = new Int32Array(ids.length);
    let ankle, cuff, pin, low, previous, footwear, jewelry;
    function sync() {
      const dress = outfit.id === "local" ? "base" : outfit.id;
      const shoe = preference("avatarShoes"), jewel = preference("avatarJewelry");
      if (dress === previous && shoe === footwear && jewel === jewelry) return;
      previous = dress; footwear = shoe; jewelry = jewel;
      ankle = shoe === "winter" && dress !== "winter";
      cuff = dress === "winter" && shoe !== "auto" && shoe !== "winter";
      pin = dress !== "gothic" && (jewel === "brooch" || jewel === "set");
      low = pin && dress === "base";
      mask.fill(-1);
      const show = (pair, on) => { for (const i of pair) mask[i] = +on; };
      if (shoe !== "auto" && shoe !== dress) {
        show(legs, dress !== "winter");
        show(tights, false);
        show(feet, shoe === "base" || ankle);
        show(slippers, shoe === "winter");
        show(flats, shoe === "green");
        show(boots, shoe === "gothic");
      }
      if (jewel !== "auto") {
        show(drops, jewel === "drops" || jewel === "set");
        mask[brooch] = +(jewel === "brooch" || jewel === "set");
      }
    }
    sync();
    const visible = original.getDrawableDynamicFlagIsVisible.bind(core);
    const opacity = original.getDrawableOpacity.bind(core);
    core.getDrawableDynamicFlagIsVisible = i => mask[i] < 0 ? visible(i) : mask[i] === 1;
    core.getDrawableOpacity = i => mask[i] < 0 ? opacity(i) : mask[i];
    core.getDrawableRenderOrders = () => {
      const source = original.getDrawableRenderOrders.call(core);
      if ((!ankle && !cuff) || source.length !== order.length) return source;
      order.set(source);
      // Preserve Cubism's per-frame permutation. Shoes go behind trouser cuffs,
      // but fluffy slippers go in front of the ankle on a bare leg.
      const back = ankle ? feet : footwear === "base" ? feet : footwear === "green" ? flats : boots;
      for (const front of ankle ? slippers : pants) for (const under of back) {
        if (order[front] < order[under]) {
          const saved = order[under]; order[under] = order[front]; order[front] = saved;
        }
      }
      return order;
    };
    core.getDrawableVertexUvs = i => ((pin && i === brooch) || (ankle && slippers.includes(i)))
      ? trim.get(i) : original.getDrawableVertexUvs.call(core, i);
    core.getDrawableVertices = i => {
      const v = original.getDrawableVertices.call(core, i);
      if (!(low && i === brooch) && !(ankle && i !== brooch && points.has(i))) return v;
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
    return {sync, destroy: () => Object.assign(core, original)};
  }

  const byId = id => document.getElementById(id);
  const root = byId("dressing-controls"), room = root?.closest(".room"), shell = root?.closest(".shell");
  let slot = slots[0], open = false, mode = "", signature = "", adapter = null;
  let hanger, rail, tray, strip, label, collapse, offer, hint;
  let proposing = false, proposal = null, lastView = "";

  function wardrobe() {
    const avatar = window.JadeAvatar;
    if (!adapter || !avatar?.outfit || !avatar.hairstyle) return undefined;
    const local = avatar.outfits.some(item => item.id === "local");
    return {outfit:avatar.outfit, hair:avatar.hairstyle, shoes:preference("avatarShoes"),
      jewels:preference("avatarJewelry"), local, section:open ? slot[0] : "",
      proposal:proposal ? [proposal.slot, proposal.id] : null};
  }

  function reportChange() {
    const look = wardrobe();
    if (proposal && (room.dataset.room !== "dressing" || !look || (proposal.id === "local" && !look.local)
        || (proposal.original !== look[proposal.slot] && look[proposal.slot] === proposal.id))) {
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
    if (proposing) {
      proposing = false;
      proposal = {slot:slot[0], id, title, original:wardrobe()?.[slot[0]]};
      refresh();
      return;
    }
    proposal = null;
    if (slot[3]) {
      window.JadePreferences?.set(slot[2], id);
      adapter.sync();
    } else {
      // Reuse Config's normal path, including voice-driven hair and a revocable local outfit.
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
      if (!next) slot = slots[0];
      mode = next;
    }
    root.hidden = !enabled;
    hanger.hidden = open;
    hanger.setAttribute("aria-expanded", String(open));
    rail.hidden = tray.hidden = !open;
    const previous = room.dataset.fitting;
    if (open) room.dataset.fitting = slot[0];
    else if (previous) delete room.dataset.fitting;
    if (previous !== room.dataset.fitting) window.JadeAvatar?.resize?.();
    if (!open) proposing = false;
    reportChange();
    if (!open) return;
    const [name, , key, items] = slot;
    const select = items ? null : byId(key);
    const options = items || Array.from(select.options, o => [o.value, o.textContent]);
    const current = items ? preference(key) : select.value;
    const loading = select?.getAttribute("aria-busy") === "true";
    const nextSignature = [name, ...options.map(([id]) => id)].join("/");
    if (signature !== nextSignature) {
      signature = nextSignature;
      strip.replaceChildren(...options.map(([id, title]) => {
        const icon = id === "auto" ? "hanger" : (name + "_" + id).replaceAll("-", "_");
        const item = button(icon, title, () => choose(id, title));
        item.dataset.item = id;
        return item;
      }));
      rail.querySelectorAll("button").forEach((el, i) => el.setAttribute("aria-pressed", String(slots[i] === slot)));
      strip.setAttribute("aria-label", slot[1]);
    }
    const title = loading ? "Chargement…" : options.find(([id]) => id === current)?.[1] || slot[1];
    const heading = proposing ? "Choisis une pièce" : title;
    const note = proposing ? "Annuler la proposition ×" : proposal ? "Proposé · " + proposal.title + " ×" : "♡ Proposer à Jade";
    if (label.textContent !== heading) label.textContent = heading;
    if (hint.textContent !== note) hint.textContent = note;
    offer.setAttribute("aria-label", proposal ? "Retirer la proposition « " + proposal.title + " »" :
      proposing ? "Annuler la proposition" : "Proposer à Jade");
    offer.setAttribute("aria-pressed", String(proposing || Boolean(proposal)));
    for (const b of strip.children) {
      const active = b.dataset.item === current;
      const shown = proposal?.slot === name && proposal.id === b.dataset.item;
      b.classList.toggle("suggested", shown);
      b.setAttribute("aria-label", (proposing ? "Proposer " : "") + b.title + (shown ? ", proposé à Jade" : ""));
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
    const feet = slot[0] === "shoes", head = slot[0] === "hair" || slot[0] === "jewels";
    const scale = feet ? Math.min(w / 1250, h / 1840)
      : Math.min(w / (head ? 1410 : 1910), h / (head ? 2140 : 4910));
    const y = feet ? end - 2410 * scale : head ? top + 2550 * scale + Math.max(0, h - scale * 2140) * .24
      : end - 2370 * scale;
    return {x:(l+r)/2 + 20*scale, y, scale};
  }

  window.JadeDressing = {
    connect(core, outfit) {
      adapter = bind(core, outfit);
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
    rail.append(button("tab_" + entry[0], entry[1], () => { slot = entry; refresh(); }, true));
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
  tray.append(offer, collapse, strip);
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
