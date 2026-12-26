/* Evaluate iris visibility from three draws of the same pose. Use the actual
 * colors in the eye meshes so blinking and a turned face do not inflate loss. */
() => {
    const { rig, data } = hairProbe,
        model = __qaModel,
        core = model.internalModel.coreModel;
    const d = core.getModel().drawables;
    JadeAvatar.setOutfit("green");
    JadeAvatar.setHairstyle("floral-long-bob");
    for (let i = 0; i < 24; i++) qaFrame([33, 0, 0, 0, 1, false, false]);
    const ids = data.panels.map((p) => d.ids.indexOf(data.prefix + p.name));
    const eyes = ["L", "R"].map((side) => d.ids.indexOf(data.prefix + "EYE_" + side + "_OPEN_MASTER"));
    const photo = document.createElement("canvas");
    const span = 1440,
        size = 580,
        y0 = 130;
    photo.width = photo.height = size;
    const ctx = photo.getContext("2d", { willReadFrequently: true });
    const width = document.getElementById("avatar-container").clientWidth;
    const r = qaApp.renderer;
    r.resolution = size / width;
    r.resize(width, width);
    r.backgroundColor = 0xfff8ec;
    r.backgroundAlpha = 1;
    const capture = () => {
        qaApp.render();
        ctx.drawImage(qaApp.view, 0, 0, size, size);
        return ctx.getImageData(0, 0, size, size).data;
    };
    const blue = (p, k) => p[k + 2] > 100 && p[k + 2] > p[k + 1] + 22 && p[k + 2] > p[k] + 55;
    function frame() {
        const original = core.getDrawableDynamicFlagIsVisible;
        const now = rig.last;
        let reference, current, previous;
        try {
            core.getDrawableDynamicFlagIsVisible = (i) => !ids.includes(i) && original.call(core, i);
            reference = capture();
            core.getDrawableDynamicFlagIsVisible = original;
            current = capture();
            rig.last = null;
            previous = capture();
        } finally {
            core.getDrawableDynamicFlagIsVisible = original;
            rig.last = now;
        }
        return eyes.map((id) => {
            const v = core.getDrawableVertices(id);
            let sx = size,
                sy = size,
                ex = 0,
                ey = 0;
            for (let i = 0; i < v.length; i += 2) {
                const x = (0.5 + (v[i] * data.ppu) / span) * size;
                const y = ((2500 - y0 - v[i + 1] * data.ppu) * size) / span;
                sx = Math.min(sx, Math.floor(x));
                sy = Math.min(sy, Math.floor(y));
                ex = Math.max(ex, Math.ceil(x));
                ey = Math.max(ey, Math.ceil(y));
            }
            let count = 0,
                lost = 0,
                old = 0;
            for (let y = sy; y <= ey; y++)
                for (let x = sx; x <= ex; x++) {
                    const k = 4 * (y * size + x);
                    if (!blue(reference, k)) continue;
                    count++;
                    if (!blue(current, k)) lost++;
                    if (!blue(previous, k)) old++;
                }
            if (count < 65) throw Error("No unoccluded iris " + id + " " + count);
            return [count, lost, old];
        });
    }
    const renderEyes = () => {
        model.scale.set(width / span);
        model.position.set(width * 0.5, ((2500 - y0) * width) / span);
        return frame();
    };
    function report(rows) {
        const ratios = rows.flatMap((row) => row.slice(-2));
        const worst = (i) => Math.max(...ratios.map((row) => row[i] / row[0]));
        const fraction = (i) => Number(worst(i).toFixed(5));
        if (worst(1) > 0.02) throw Error("Hair across iris: " + JSON.stringify(rows));
        return {
            poses: rows.length,
            worstFractionBefore: fraction(2),
            worstFractionAfter: fraction(1),
            samples: rows,
        };
    }
    const results = [];
    for (const x of [0, 1, -1, 0.52, -0.52]) {
        for (const y of [0, -0.8, 0.8]) {
            for (let i = 0; i < 20; i++) qaFrame([32, x, y, 0, 1, false, false]);
            results.push([
                Math.round(qaFinal.ParamAngleX),
                Math.round(qaFinal.ParamAngleY),
                ...renderEyes(),
            ]);
        }
    }
    const yaw = results.map((row) => row[0]);
    if (Math.min(...yaw) > -22 || Math.max(...yaw) < 22) throw Error("Missing turn");

    // Gaze plus idle may never hit +30°. Lock just the three input axes
    // on the separate test page, leaving the renderer and hair solver intact.
    const corners = [],
        internal = model.internalModel,
        emit = internal.emit;
    const pose = new Map();
    try {
        internal.emit = function (event, ...args) {
            if (event === "beforeModelUpdate") {
                for (const [id, value] of pose) core.setParameterValueById(id, value);
            }
            return emit.call(this, event, ...args);
        };
        for (const x of [30, -30])
            for (const y of [0, -25, 25])
                for (const z of [0, 20, -20]) {
                    pose.set("ParamAngleX", x).set("ParamAngleY", y).set("ParamAngleZ", z);
                    for (let i = 0; i < 16; i++) qaFrame([33, x / 30, y / 30, 0, 1, false, false]);
                    if ([...pose].some(([id, expected]) => Math.round(qaFinal[id]) !== expected))
                        throw Error("Missing locked head pose");
                    corners.push([x, y, z, ...renderEyes()]);
                }
    } finally {
        internal.emit = emit;
    }
    return { ...report(results), lockedAngles: report(corners) };
};
