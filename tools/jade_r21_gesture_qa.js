/* Offline integration with the real lookbook rules and the Lab's geometry probes. */
window.motionQA = async ({ app, doll, c, raw, ids, fit, index, verifyLook, enumerate, handAtlas }) => {
    const data = await fetch("/assets/r21-joints.json").then((r) => r.json());
    const originalVertices = c.getDrawableVertices.bind(c);
    const rig = ArticulatedMotion.attach(c, data, handAtlas);
    const guard = MotionValidator.instrument(c, rig, data, originalVertices);
    const visible = (i) => c.getDrawableDynamicFlagIsVisible(i) && c.getDrawableOpacity(i) > 0.001;
    const show = (name) => visible(index.get(name));
    const order = () => c.getDrawableRenderOrders();
    const presets = {
        green: ["green", "green", 0, "green", 0, 0],
        winter: ["winter", "winter", 1, "winter", 0, 0],
        rose: ["rose", "rose", 56, "rose", 1, 0, 2],
        gothic: ["gothic", "gothic", 6, "gothic", 0, 3],
        mixed: ["green", "winter", 33, "rose", 1, 2, 1],
        wrapped: ["green", "rose", 8, "green", 0, 0],
        dress: ["gothic", "green", 8, "gothic", 1, 3, 2],
        open: ["rose", "winter", 0, "rose", 0, 0],
        cozyFlat: ["winter", "winter", 1, "rose", 0, 0],
    };
    // Exercise the same arm under both long knits, with the local skin as the control.
    // These looks are numerical checks only. They are never part of a public sheet.
    if (doll.textures.length > handAtlas + 1) {
        presets.local = ["local", "local", 0, "base", 0, 0];
        presets.underCozy = ["local", "local", 1, "base", 0, 0];
        presets.underRose = ["local", "local", 8, "base", 0, 0];
        presets.localAccessories = ["local", "local", 0, "rose", 1, 3, 2];
    }
    const accessories = ["", "BOB_BOW", "ROSE_BARRETTE"];
    const reset = () => {
        rig.player.stop(0, true);
        rig.step(0, false, false);
    };
    function evaluate(look, yaw = 0) {
        fit(look);
        c.setParameterValueById("ParamAngleX", yaw);
        c.update();
    }
    function begin(id, side) {
        reset();
        if (!rig.player.start(id, side, 0)) throw Error("unplayable " + id);
    }
    // The cuff has to enclose a relaxed hand even before the first
    // gesture, on its last frame, and with an inner and outer knit together.
    function restCuffs(look) {
        evaluate(look);
        reset();
        const z = guard.stack();
        verifyLook(look, z);
        for (const a of data.arms) {
            if (!a.seatAtRest?.some(show)) continue;
            const find = (part, bare) => {
                const matches = a.panels.filter((p) =>
                    p.part === part && (p.src === a.skin) === bare && show(p.slot)
                );
                if (matches.length !== 1) throw Error("Missing or repeated " + part + " on " + look);
                return z[index.get(matches[0].slot)];
            };
            const front = find("fore", false);
            const rear = find("cuff", false);
            const wrist = find("fore", true);
            const relaxed = find("relaxed", true);
            if (!(rear < wrist && wrist < relaxed && relaxed < front) || show(a.palm))
                throw Error("Wrong opening at rest " + look);
            const torso = index.get("RESTORED_TORSO");
            if (visible(torso) &&
                c.getDrawableVertexIndexCount(torso) !== data.wings.RESTORED_TORSO.covered.length)
                throw Error("Inner short sleeve visible " + look);
            guard.report.restCuffs = (guard.report.restCuffs || 0) + 1;
        }
    }
    const samples = new Map();
    function catalogue() {
        const groups = new Map(),
            lower = new Map(),
            layers = new Set();
        const lowerIds = Object.entries(data.groups)
            .filter(([g]) => /^(leg|foot)/.test(g))
            .flatMap(([, names]) => names.map((name) => index.get(name)));
        // Include each skirt and the substitutes used by the local material.
        lowerIds.push(
            ...["RESTORED_SKIRT", "NOIR_SKIRT", "ROSE_JUPE", "BASE_BRIEF"].map((n) => index.get(n))
        );
        let count = 0;
        begin("wave", "right");
        function inspectLook(look) {
            fit(look);
            rig.step(data.clips.wave.accent, false, false);
            const z = order();
            verifyLook(look, z);
            const signature = [];
            for (const a of data.arms) {
                const palm = index.get(a.palm);
                const hand =
                    a.side === "R" ? palm : index.get(a.panels.find((p) => p.part === "relaxed").slot);
                if (!visible(hand) || z[hand] <= z[index.get("RESTORED_TORSO")])
                    throw Error("Missing hand " + look);
                if (a.side === "R" && c.getDrawableTextureIndices(hand) !== handAtlas)
                    throw Error("Wrong atlas");
                const cuffs = a.panels.filter((p) => p.part === "cuff" && visible(index.get(p.slot)));
                const fronts = a.panels.filter(
                    (p) => p.part === "fore" && p.src !== a.skin && visible(index.get(p.slot))
                );
                const skin = index.get(a.panels.find((p) => p.part === "fore" && p.src === a.skin).slot);
                if (fronts.length > 1 || fronts.length !== cuffs.length || z[skin] >= z[hand])
                    throw Error("Inconsistent wrist stack " + look);
                if (cuffs.length && z[index.get(cuffs[0].slot)] >= z[skin])
                    throw Error("Back of cuff above arm " + look);
                for (const p of a.panels) {
                    const i = index.get(p.slot);
                    if (!visible(i)) continue;
                    layers.add(p.src);
                    if (p.part === "fore" && p.src !== a.skin && z[i] <= z[hand])
                        throw Error("Cuff behind hand " + look);
                    signature.push(i, c.getDrawableTextureIndices(i), z[i]);
                }
            }
            for (const name of [
                "RESTORED_TORSO",
                "BASE_BRA",
                "HIVER_MAILLE",
                "ROSE_CACHECOEUR",
                "NOIR_BODICE",
            ]) {
                const i = index.get(name);
                if (visible(i)) signature.push(i, z[i], c.getDrawableTextureIndices(i));
            }
            // Equivalent arm and sleeve layouts share a bind test. Lower-body order is
            // still checked on every single look, with the original footwear contract.
            const k = signature.join(",");
            if (!groups.has(k)) groups.set(k, look);
            const lowerKey = lowerIds
                .filter(visible)
                .sort((a, b) => z[a] - z[b])
                .map((i) => [i, c.getDrawableTextureIndices(i)].join(":"))
                .join(",");
            if (!lower.has(lowerKey)) lower.set(lowerKey, look);
            count++;
        }
        enumerate(inspectLook);
        const examples = [...new Set([...groups.values(), ...lower.values()])];
        samples.clear();
        for (const [i, look] of examples.entries()) samples.set("bind-" + i, look);
        let pins = 0;
        for (const style of [0, 1])
            for (let i = 0; i < accessories.length; i++) {
                evaluate(["green", "green", 0, "green", style, 0, i]);
                guard.stack();
                for (let j = 1; j < 3; j++)
                    if (show(accessories[j]) !== (i === j)) throw Error("Barrette " + style + " " + i);
                pins++;
            }
        for (const look of examples) {
            evaluate(look);
            rig.step(data.clips.wave.accent, false, false);
            const z = guard.stack();
            verifyLook(look, z);
            for (const a of data.arms)
                for (const p of a.panels) {
                    const i = index.get(p.slot);
                    if (visible(i) && c.getDrawableVertices(i).some((v) => !Number.isFinite(v)))
                        throw Error(p.src + " non-finite");
                }
        }
        for (const look of [...examples, ...Object.values(presets)]) restCuffs(look);
        reset();
        return {
            count,
            classes: groups.size,
            lower: lower.size,
            pins,
            layers: [...layers],
            samples: Object.fromEntries(samples),
        };
    }
    // The thumb and fingertips belong to the painted hand, independently
    // of which anatomical arm is leading and whether the view is cropped.
    function checkPalms(replay) {
        let hands = 0;
        for (const a of Object.values(rig.arms)) {
            if (!visible(a.palm)) continue;
            const thumb = guard.landmark(a.palm, 880, 825);
            const fingers = guard.landmark(a.palm, 653, 901);
            const base = guard.landmark(a.palm, 1018, 943);
            const out = a.out;
            if (
                a.hand !== data.hands.offer ||
                (thumb[0] - base[0]) * out < 36 ||
                (fingers[0] - thumb[0]) * out < 60 ||
                thumb[1] > fingers[1] - 12
            )
                throw Error("Inward or inverted palm " + JSON.stringify({ replay, thumb, fingers, base }));
            hands++;
        }
        if (hands !== (replay.id === "shrug" ? 2 : 1))
            throw Error("Wrong number of upturned palms " + JSON.stringify(replay));
        guard.report.upturned = (guard.report.upturned || 0) + hands;
    }
    function series(name, inc) {
        const look = presets[name] || samples.get(name);
        for (const [id, clip] of Object.entries(data.clips))
            for (const side of ["left", "right"])
                for (const tight of [true, false]) {
                    evaluate(look, side === "left" ? -29 : 29);
                    begin(id, side);
                    rig.step(0, false, tight);
                    guard.bind();
                    for (let ms = 1; ms < clip.duration; ms += inc) {
                        rig.step(ms, false, tight);
                        const replay = { id, ms, side, name, tight };
                        guard.sample(replay);
                        if (
                            (id === "offer_palm" || id === "shrug") &&
                            ms >= clip.accent - 30 &&
                            ms <= clip.accent + 220
                        )
                            checkPalms(replay);
                    }
                    rig.step(clip.duration, false, tight);
                    if (rig.player.run || rig.player.previous) throw Error("No return to rest " + id);
                }
        reset();
        return guard.report;
    }
    let playKey,
        clock = 0,
        previous = 0;
    function capture({ id, ms, side, name, tight, yaw = 0, shake = 0, drag = 0, alpha = false }) {
        if (!Object.hasOwn(presets, name) || presets[name].includes("local")) throw Error("No private renders");
        const key = [name, id, side, tight].join("/");
        if (key !== playKey || ms <= previous) {
            begin(id, side);
            playKey = key;
            for (let t = 0; t < 45; t++) JadeDressing.motion((clock += 28), 0, 0, 0, 0);
        }
        evaluate(presets[name], yaw);
        rig.step(ms, false, tight);
        const [x, y] = rig.player.inertia;
        JadeDressing.motion(
            (clock += Math.min(50, Math.max(1, ms - previous))),
            Math.max(-1, Math.min(1, x + drag + shake)),
            y,
            shake,
            0
        );
        c.update();
        previous = ms;
        const { width: w, height: h } = app.renderer;
        const scale = tight ? (w * 1.56) / 3840 : Math.min(w / 3300, h / 4950);
        doll.scale.set(scale);
        doll.position.set(w / 2, h * 0.021 + scale * 2440);
        app.renderer.backgroundColor = 0xfff7eb;
        app.renderer.backgroundAlpha = alpha ? 0 : 1;
        app.render();
        return app.view.toDataURL("image/png").split(",")[1];
    }
    Object.assign(window, { gestureQA: { catalogue, series, capture } });
    return Object.keys(presets);
};
