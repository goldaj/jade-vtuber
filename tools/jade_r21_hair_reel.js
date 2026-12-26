/* Side-by-side replay on a single model. The only toggled component is the
 * secondary hair view. Both halves must see identical SDK vertices and time. */
() => {
    const avatar = JadeAvatar,
        model = __qaModel,
        r = qaApp.renderer;
    const { rig } = hairProbe;
    const width = document.getElementById("avatar-container").clientWidth;
    const prefs = new Map([["avatarDecoration", "daisy"]]);
    window.JadePreferences = { get: (k, d) => prefs.get(k) ?? d, set: (k, v) => prefs.set(k, v) };
    avatar.setOutfit("green");
    avatar.setHairstyle("floral-long-bob");
    r.resolution = 640 / width;
    r.resize(width, (width * 646) / 640);
    r.backgroundAlpha = 1;
    const sheet = document.createElement("canvas");
    sheet.width = 1280;
    sheet.height = 720;
    const ctx = sheet.getContext("2d");
    function place() {
        const s = width / 1630;
        model.scale.set(s);
        model.position.set(width * 0.5, 2530 * s);
    }
    const ease = (t) => 0.5 - 0.5 * Math.cos(Math.PI * Math.min(1, Math.max(0, t)));
    const pulse = (t, a, b, d = 0.4) => ease((t - a) / d) - ease((t - b) / d);
    let last = null;
    const cream = 0xfff8ec;
    r.backgroundColor = cream;
    for (let i = 0; i < 27; i++) qaFrame([40, 0, 0.1, 0, 1, false, false]);
    window.photo = (n) => {
        const t = n / 25;
        const x = 0.88 * pulse(t, 1.05, 2.25, 0.68) - 0.88 * pulse(t, 2.27, 3.8, 0.82);
        const y = 0.18 * x - 0.65 * pulse(t, 4.35, 5.08, 0.42);
        if (n >= 146 && n < 179) {
            const dx = 23 * Math.sin((n - 146) * 0.31);
            if (!avatar.moveView(dx, 8 * Math.cos((n - 146) * 0.31))) throw Error("Drag refused");
        }
        if (n === 180) avatar.resetView();
        if (n === 207 && !avatar.nudgeFromShake(-0.89, 0.38)) throw Error("Shake refused");
        if (n === 254) {
            const status = avatar.performGesture(
                { value: "wave", side: "left" },
                { ref: "bob-wave" },
            ).status;
            if (status !== "accepted") throw Error("Wave refused");
        }
        place();
        const { frame: f } = qaFrame([
            40,
            x,
            y,
            0,
            [20, 21, 115, 116, 194, 195, 286, 287].includes(n) ? 0 : 1,
            false,
            false,
        ]);
        if (rig.last === null) throw Error("Missing hairstyle");
        const phase =
            t < 1
                ? "Au repos"
                : t < 4.2
                  ? "Rotation"
                  : t < 5.7
                    ? "Inclinaison"
                    : t < 8
                      ? "Déplacement au doigt"
                      : t < 10
                        ? "Secousse"
                        : "Salut de la main";
        ctx.fillStyle = "#fff8ec";
        ctx.fillRect(0, 0, 1280, 720);
        const stamp = rig.last;
        try {
            rig.last = null;
            qaApp.render();
            ctx.drawImage(qaApp.view, 0, 0, 640, 646);
            if (rig.last !== null) throw Error("A second model update occurred");
        } finally {
            rig.last = stamp;
        }
        qaApp.render();
        ctx.drawImage(qaApp.view, 640, 0, 640, 646);
        ctx.strokeStyle = "#dddcce";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(640, 0);
        ctx.lineTo(640, 646);
        ctx.stroke();
        ctx.fillStyle = "#193c37";
        ctx.fillRect(0, 646, 1280, 74);
        ctx.textAlign = "left";
        ctx.font = "600 23px Segoe UI, sans-serif";
        ctx.fillStyle = "#fff8ec";
        ctx.fillText("Avant", 32, 691);
        ctx.textAlign = "right";
        ctx.fillStyle = "#b7f4d0";
        ctx.fillText("Carré fleuri · mèches souples", 1248, 691);
        ctx.textAlign = "center";
        ctx.font = "21px Segoe UI, sans-serif";
        ctx.fillStyle = "#fff8ec";
        ctx.fillText(phase, 640, 691);
        ctx.fillStyle = "#d8bf83";
        ctx.fillRect(0, 646, (1280 * n) / 313, 3);
        last = f.ParamAngleX;
        return { image: sheet.toDataURL(), angle: last };
    };
};
