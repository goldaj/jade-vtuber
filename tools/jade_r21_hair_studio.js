/* Capture still context from the host at the exact same time as the unbent
 * roots. Only the local preview uses these layers. Game geometry stays live. */
() => {
    const model = __qaModel,
        r = qaApp.renderer;
    const c = model.internalModel.coreModel,
        d = c.getModel().drawables;
    const { rig, data } = hairProbe;
    const prefs = new Map([["avatarDecoration", "daisy"]]);
    window.JadePreferences = { get: (k, d) => prefs.get(k) ?? d, set: (k, v) => prefs.set(k, v) };
    JadeAvatar.setOutfit("green");
    JadeAvatar.setHairstyle("floral-long-bob");
    const width = document.getElementById("avatar-container").clientWidth;
    const span = 1900,
        size = 1360;
    r.resolution = size / width;
    r.resize(width, width);
    r.backgroundColor = 0;
    r.backgroundAlpha = 0;
    for (let i = 0; i < 24; i++) qaFrame([33, 0, 0, 0, 1, false, false]);
    model.scale.set(width / span);
    model.position.set(width / 2, (2550 * width) / span);
    const order = c.getModel().getRenderOrders?.() || d.renderOrders;
    const geo = data.panels.map((p) => {
        const i = d.ids.indexOf(data.prefix + p.name);
        if (i < 0 || c.getDrawableOpacity(i) < 0.99) throw Error("No mesh " + p.name);
        return { n: p.name, v: Array.from(d.vertexPositions[i]), tex: d.textureIndices[i], z: order[i] };
    });
    const layers = new Set(geo.map((p) => p.z));
    const top = 2550 / data.ppu,
        bottom = (2550 - span) / data.ppu;
    const left = (-0.5 * span) / data.ppu,
        right = -left;
    const bounds = [left, bottom, right, top];
    const inserts = [];
    const visible = c.getDrawableDynamicFlagIsVisible;
    let last = -Infinity;
    try {
        for (const z of [...Array.from(layers).sort((a, b) => a - b), d.ids.length]) {
            const between = (i) => order[i] > last && order[i] < z && visible.call(c, i);
            if (d.ids.some((id, i) => between(i) && c.getDrawableOpacity(i) > 0)) {
                c.getDrawableDynamicFlagIsVisible = between;
                qaApp.render();
                inserts.push({ bounds, z: z - 0.5, png: qaApp.view.toDataURL() });
            }
            last = z;
        }
    } finally {
        c.getDrawableDynamicFlagIsVisible = visible;
    }
    return { sample: { prefix: data.prefix, sha256: data.export, geo }, inserts };
};
