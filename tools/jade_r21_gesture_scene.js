/* Run against the application's camera, wardrobe, gesture scheduler and expression clock. */
async (pilots) => {
    const avatar = JadeAvatar,
        core = __qaModel.internalModel.coreModel;
    const data = await fetch("/assets/r21-joints.json").then((r) => r.json());
    const labels = Object.keys((await fetch("/assets/intent-visuals.json").then((r) => r.json())).intents);
    const out = { poses: 0, transitions: 0, receipts: {}, angles: [0, 0], outfits: [], interactions: 0 };
    const expect = (value, message) => {
        if (!value) throw Error(message);
    };
    expect(avatar.bodyState.jointMotion, "Missing delivered rig " + JSON.stringify(avatar.bodyState));
    const frame = (dt, x, y, n, draw = false) =>
        qaFrame([dt, x, y, n % 5 ? 0.4 : 0, n % 8 === 7 ? 0 : 1, true, draw]);
    const outfits = ["green", "winter", "rose", "gothic"];
    const events = [];
    document.addEventListener("jade-gesture-state", () => {
        const { value, status } = avatar.bodyState.performance || {};
        events.push({ value, status });
        out.receipts[status] = (out.receipts[status] || 0) + 1;
    });
    const start = (id, side, ref, phrase = true) => {
        const got = avatar.performGesture({ value: id, side }, { phrase, ref });
        expect(got.status === "accepted", id + " refused " + JSON.stringify(got));
    };
    for (const [j, key] of labels.entries())
        for (let variant = 0; variant < 2; variant++) {
            await qaStart([key, variant, true]);
            const side = variant ? "left" : "right",
                dir = variant ? 1 : -1;
            const choice = outfits[(j + variant) % 4];
            expect(avatar.setOutfit(choice), "unknown outfit");
            expect(avatar.setHairstyle(variant ? "floral-long-bob" : "classic"), "hair change failed");
            if (!out.outfits.includes(choice)) out.outfits.push(choice);
            for (let i = 0; i < 6; i++) frame(60, dir, 0.3, i);
            const ref = key + variant;
            for (const [i, id] of pilots.entries()) {
                const x = dir * (i % 2 ? 1 : -1),
                    y = i % 2 ? 0.4 : -0.4;
                const marker = ref + "-" + id;
                start(id, side, marker);
                expect(
                    avatar.performGesture({ value: id, side }, { ref: marker }).status === "duplicate",
                    "duplicate"
                );
                const accent = data.clips[id].accent;
                let snap;
                for (let f = 0; f < 10; f++) {
                    if (j === 0 && f === 3) {
                        if (i === 2) expect(avatar.setOutfit("winter"), "change");
                        if (i === 0) expect(avatar.nudgeFromShake(0.75, -0.45), "shake");
                        if (i === 3) expect(avatar.moveView(15, -8), "drag");
                        if (i === 4) expect(avatar.zoomView(0.76, 180, 405), "zoom");
                        if (i === 5) expect(avatar.resetView(), "reset");
                        if (i !== 1) out.interactions++;
                    }
                    snap = frame(accent / 10, x, y, f, f === 9);
                }
                const state = avatar.bodyState.performance;
                expect(
                    state?.value === id && state.status === "started",
                    "missing accent " + marker + " " + JSON.stringify(state)
                );
                const { ParamAngleX: yaw, ParamMouthOpenY: mouth } = snap.frame;
                out.angles = [Math.min(out.angles[0], yaw), Math.max(out.angles[1], yaw)];
                expect(Number.isFinite(yaw) && mouth > 0, "mouth/angle " + marker + " " + mouth + " " + yaw);
                expect(
                    snap.samples.length === 1 &&
                        snap.samples[0].group.toLowerCase() === key &&
                        snap.samples[0].index === variant,
                    "Expected a single facial variant " + marker + " " + JSON.stringify(snap.samples)
                );
                expect(
                    snap.calls.every(
                        (c) => c.group === "Idle" || (c.group.toLowerCase() === key && c.index === variant)
                    ),
                    "expression replaced " + marker + " " + JSON.stringify(snap.calls)
                );
                expect(snap.canvasCount === 1, "multiple active renderers");
                const order = core.getDrawableRenderOrders();
                expect(new Set(order).size === order.length, "order");
                out.poses++;
                if (i) out.transitions++;
            }
            for (let n = 0; n < 20; n++) frame(100, 0, 0, n, n === 19);
            expect(avatar.bodyState.performance?.status === "confirmed", "missing completion " + ref);
        }
    expect(
        out.poses === 120 &&
            out.receipts.started === 120 &&
            out.receipts.interrupted === 100 &&
            out.receipts.confirmed === 20 &&
            out.angles[0] < -10 &&
            out.angles[1] > 10,
        JSON.stringify(out)
    );
    start("hand_to_heart", "right", "hold");
    for (let n = 0; n < 35; n++) frame(100, 0.65, 0.36, n, n === 34);
    expect(avatar.bodyState.performance?.status === "started", "premature release");
    expect(avatar.performGesture({ value: "keep", side: "auto" }).status === "accepted", "keep refused");
    jadeReset();
    expect(avatar.bodyState.performance?.status === "interrupted", "reset not propagated");
    expect(avatar.performGesture({ value: "invented" }).status === "refused", "invented gesture");
    return out;
};
