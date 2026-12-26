/* Two separate takes through the real r21 application. No frame interpolation. */
async () => {
    const avatar = JadeAvatar,
        model = __qaModel;
    const rig = await fetch("/assets/r21-joints.json").then((r) => r.json());
    const wardrobe = new Map();
    window.JadePreferences = {
        get: (k, fallback) => wardrobe.get(k) ?? fallback,
        set: (k, v) => wardrobe.set(k, v),
    };
    const names = {
        wave: "Petit coucou",
        offer_palm: "Paume offerte",
        hand_to_heart: "Main sur le cœur",
        shrug: "Haussement d’épaules",
        step_back: "Petit recul",
        victory: "Petite victoire",
    };
    const outfits = { green: "Robe verte", winter: "Cozy", gothic: "Nocturne", rose: "Rose poudré" };
    const expressions = {
        playful: "Enjouée",
        neutral: "Neutre",
        curious: "Curieuse",
        serious: "Sérieuse",
        excited: "Enthousiaste",
        tender: "Tendre",
        reassuring: "Rassurante",
        surprised: "Surprise",
        angry: "Colère",
        sad: "Triste",
    };
    const looks = [
        [
            ["winter", "playful"],
            ["green", "neutral"],
        ],
        [
            ["rose", "curious"],
            ["gothic", "serious"],
        ],
        [
            ["green", "tender"],
            ["winter", "reassuring"],
        ],
        [
            ["gothic", "playful"],
            ["rose", "curious"],
        ],
        [
            ["winter", "surprised"],
            ["green", "angry"],
        ],
        [
            ["green", "excited"],
            ["rose", "playful"],
        ],
    ];
    const panel = document.createElement("canvas"),
        q = panel.getContext("2d", { alpha: false });
    const w = (panel.width = 640),
        h = (panel.height = 1080),
        top = 126,
        inner = 900;
    const target = document.getElementById("avatar-container");
    const width = target.clientWidth;
    qaApp.renderer.resolution = w / width;
    qaApp.renderer.resize(width, (inner * width) / w);
    let clip, idx, id, portrait, bg, at, selected, title;
    window.reelTake = async ([key, i, tight]) => {
        idx = i;
        id = key;
        portrait = tight;
        const [look, face] = looks[i][Number(tight)];
        const letter = (i + Number(tight)) % 2;
        selected = outfits[look] + "   /   " + expressions[face] + " " + (letter ? "B" : "A");
        if (!avatar.setOutfit(look) || !avatar.setHairstyle(letter ? "floral-long-bob" : "classic"))
            throw Error("missing preset " + look);
        await qaStart([face, letter, true]);
        clip = rig.clips[id];
        title = names[id];
        bg = tight ? "#f2eddf" : "#fdf8ee";
        qaApp.renderer.backgroundAlpha = 1;
        qaApp.renderer.backgroundColor = Number.parseInt(bg.slice(1), 16);
        const scale = (width * (tight ? 1.62 : 1.04)) / rig.canvas[0];
        const placement = () => {
            model.scale.set(scale);
            model.position.set(width * 0.5, width * (tight ? 0.03 : 0.045) + scale * 2440);
        };
        for (let n = 0; n < 10; n++) {
            placement();
            qaFrame([40, 0, 0, 0, 1, true, false]);
        }
        placement();
        at = 0;
        window.reelPlacement = placement;
        return {
            duration: clip.duration,
            accent: clip.accent,
            face,
            letter,
            look,
            id,
            side: tight ? "left" : "right",
            tight,
        };
    };
    const type = (font, x, y, label, color) => {
        q.font = font;
        q.fillStyle = color;
        q.fillText(label, x, y);
    };
    window.reelFrame = (ms) => {
        window.reelPlacement();
        if (!at && ms > 0) {
            const result = avatar.performGesture(
                { value: id, side: portrait ? "left" : "right" },
                { phrase: false }
            );
            if (result.status !== "accepted") throw Error("unavailable " + id);
        }
        const progress = ms / clip.duration,
            f = Math.sin(5.2 * progress);
        const voice = progress < 0.93;
        const mouth = voice
            ? Math.max(0, 0.15 + 0.17 * Math.sin(0.024 * ms) + 0.1 * Math.sin(0.033 * ms))
            : 0;
        const blink = Math.min(1, Math.abs(progress - 0.8) * 24);
        qaFrame([
            ms - at,
            (portrait ? -0.34 : 0.31) * f,
            0.13 * Math.sin(progress * 3.1),
            mouth,
            blink,
            voice,
            true,
        ]);
        at = ms;
        q.fillStyle = bg;
        q.fillRect(0, 0, w, h);
        q.drawImage(qaApp.view, 0, top, w, inner);
        const ink = "#143e34",
            soft = "#436556";
        if (!portrait) {
            type("bold 19px Segoe UI", 35, 44, "JADE    /    CORPS EN MOUVEMENT", soft);
            type("bold 44px Georgia", 35, 99, title, ink);
        } else {
            type(
                "bold 19px Segoe UI",
                35,
                44,
                "PRISE " + String(idx + 1).padStart(2, "0") + "    /    06",
                soft
            );
            type("600 27px Segoe UI", 35, 95, "Même geste, côté opposé", ink);
        }
        type("600 20px Segoe UI", 35, h - 20, portrait ? "PLAN SERRÉ" : "EN PIED", soft);
        q.textAlign = "right";
        type("21px Segoe UI", w - 35, h - 20, selected, ink);
        q.textAlign = "left";
        q.fillStyle = "#d6d5bd";
        q.fillRect(35, 119, w - 70, 2);
        q.fillStyle = "#488268";
        q.fillRect(35, 118, (w - 70) * Math.min(1, progress), 4);
        return panel.toDataURL("image/png").split(",")[1];
    };
};
