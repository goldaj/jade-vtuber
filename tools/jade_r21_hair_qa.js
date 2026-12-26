/* Replay the shipping SDK, art, camera, inputs and scheduler on one avatar.
 * The test page alone supplies the passive rig probe. No hooks in the app. */
async (pilots) => {
    const { rig, data } = window.hairProbe,
        monitor = new StrandMonitor(rig, data);
    const av = JadeAvatar,
        core = __qaModel.internalModel.coreModel,
        raw = core.getModel();
    const ids = data.panels.map((p) => raw.drawables.ids.indexOf(data.prefix + p.name));
    const inputs = () => ids.map((i) => raw.drawables.vertexPositions[i]);
    const labels = Object.keys(
        (await fetch("/assets/intent-visuals.json").then((r) => r.json())).intents,
    );
    const outfits = ["green", "winter", "rose", "gothic"];
    const bob = "floral-long-bob";
    const expect = (v, msg) => {
        if (!v) throw Error(msg);
    };
    expect(av.setHairstyle(bob) && av.bodyState.jointMotion, "Missing long bob or gesture rig");
    const turns = [0, 0],
        gestures = new Set();
    const update = (dt, x, y, n, draw = false, playing = false) => {
        const { frame: f } = qaFrame([
            dt,
            x,
            y,
            playing && n % 4 ? 0.38 : 0,
            n % 57 === 51 ? 0 : 1,
            playing,
            draw,
        ]);
        const a = f.ParamAngleX;
        turns[0] = Math.min(turns[0], a);
        turns[1] = Math.max(turns[1], a);
        expect(rig.last === performance.now(), "Hair not using the displayed pose");
        monitor.sample(Math.round(performance.now() - start), inputs());
    };
    const start = performance.now();
    for (let i = 0; i < 60; i++) update(32, 0, 0, i, !i);
    // An isolated impulse and return is handy for comparing strand motion.
    for (let i = 0; i < 126; i++) {
        const x = i < 13 ? i / 13 : i < 29 ? 1 - (i - 13) / 8 : i < 48 ? -1 + (i - 29) / 19 : 0;
        update(25, x, 0.15 * x, i);
    }
    const motion = structuredClone(monitor.trace);
    for (const [j, key] of labels.entries())
        for (let v = 0; v <= 1; v++) {
            const id = pilots[(j * 2 + v) % pilots.length],
                side = v ? "right" : "left";
            expect(av.setOutfit(outfits[(j + v) % outfits.length]), "Outfit selection");
            await qaStart([key, v, true]);
            const gesture = av.performGesture(
                { value: id, side },
                { phrase: true, ref: "hair-" + key + "-" + v },
            );
            expect(gesture.status === "accepted", id + " refused");
            gestures.add(id);
            for (let i = 0; i < 54; i++) {
                if (i === 14)
                    expect(av.nudgeFromShake(v ? 0.86 : -0.86, (j % 2 ? 1 : -1) * 0.52), "No shake");
                if (i > 32 && i < 38)
                    expect(av.moveView(i < 36 ? 32 : -28, (v ? 1 : -1) * 12), "No drag");
                const dir = v ? 1 : -1;
                update(
                    [16, 25, 41, 33][i % 4],
                    dir * Math.cos(i * 0.13),
                    0.71 * Math.sin(i * 0.19),
                    i,
                    i === 15,
                    true,
                );
            }
            av.resetView();
            jadeReset();
            for (let n = 0; n < 11; n++) update(45, 0, 0, n);
        }
    expect(
        gestures.size === pilots.length && turns[0] <= -29.8 && turns[1] >= 29.8,
        "Missing test poses",
    );
    for (let i = 0; i < 3; i++) {
        expect(av.setHairstyle("classic"), "Classic unavailable");
        qaFrame([33, 0.8, -0.4, 0, 1, false, true]);
        expect(
            rig.last === null &&
                ids.every((id, n) => core.getDrawableVertexCount(id) === data.panels[n].count),
            "Stale bob",
        );
        expect(av.setHairstyle(bob), "Bob unavailable");
        update(33, -0.74, 0.23, i, true);
        expect(
            ids.every((id, n) => core.getDrawableVertexCount(id) === data.panels[n].uv.length / 2),
            "Missing panel",
        );
    }
    update(950, 0, 0, 0, true);
    expect(
        rig.strands.every((s) => s.axis[1] === 0 && s.axis[3] === 0),
        "Retained velocity on resume",
    );
    return {
        ...monitor.summary(),
        turns,
        variants: labels.length * 2,
        gestures: [...gestures],
        outfits,
        trace: motion,
    };
};
