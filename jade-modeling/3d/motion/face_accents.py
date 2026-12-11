"""Standing mobile r21 face details sampled on the source motion clock."""

# Keys mirrored from src/jade_runtime/mobile_web/r21-face-details.js.
# Speech, held poses and transitions belong to the runtime, outside this bake.
DIRECTIONS = {
    "Excited_B": {"depth": [(0, 0), (.18, -.20), (.34, -.42), (.46, -.34),
                            (.68, 1), (.80, .92), (1.08, .38), (1.55, .18)]},
    "Serious_A": {"depth": [(0, 0), (.18, -.30), (.39, -.64), (.63, -.58), (1.10, -.43)]},
    "Sad_B": {"tear": [(0, 0), (.31, 0), (.54, .48), (.78, .76),
                       (1.07, 1), (1.35, .86), (1.74, .72)]},
    "Surprised_A": {
        "wide": [(0, 0), (.10, .10), (.30, 1)],
        "round": [(0, 0), (.12, .15), (.28, 1)],
        "restOpening": [(0, 0), (.12, 0), (.28, .68), (.62, .68), (.90, 0)],
    },
    "Surprised_B": {"wide": [(0, 0), (.13, .08), (.30, 1)]},
}


def ease(value):
    x = max(0, min(1, value))
    return x * x * (3 - 2 * x)


def curve(keys, seconds):
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if seconds < t1:
            return v0 + (v1 - v0) * ease((seconds - t0) / (t1 - t0))
    return keys[-1][1]


def apply_face_accent(name, seconds, values):
    """Compose the isolated, silent mobile accent over the native parameters."""
    detail = {key: curve(keys, seconds) for key, keys in DIRECTIONS.get(name, {}).items()}
    if "depth" in detail:
        values["headDepth"] = detail["depth"]
    if "tear" in detail:
        values["tearGlint"] = detail["tear"] * ease((values.get("ParamEyeLOpen", 1) - .10) / .42)
    if "wide" in detail:
        opening = max(values.get("ParamMouthOpenY", 0), detail.get("restOpening", 0))
        values["ParamMouthOpenY"] = opening
        values["mouthQuietLine"] = 1 - ease(opening / .18)
        if "round" in detail:
            values["mouthRound"] = detail["round"] * ease(opening / .055)
        form = values.get("ParamMouthForm", 0)
        values["ParamMouthForm"] = -.70 + (form + .70) * ease(opening / .16)
        # Each iris follows its own aperture, just as on the mobile renderer.
        for side in "LR":
            values["irisSmall." + side] = detail["wide"] * ease(
                (values.get(f"ParamEye{side}Open", 1) - .08) / .65)
