"""Standing mobile r21 face details sampled on the source motion clock."""

from mobile_face import detail_curves, mobile_face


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
    timing, upper, held = mobile_face(name)
    for channel, keys in timing.items():
        values[channel] = curve(keys, seconds)
    if upper:
        # Mobile composes these on top of motion3. Enter without a pop even
        # if a DCC plays the GLB directly, without the salon's crossfade.
        amount = ease(seconds / .14)
        values["ParamMouthForm"] = amount * upper["mouth"]
        for i, side in enumerate("LR"):
            for kind, prefix in (("fold", "EarFold"), ("ears", "EarFollow"), ("lidTension", "RefusalLid")):
                # The rig has ear hinges. The extra refusal follow is only
                # for the legacy 2D model that lacked those hinges.
                if kind not in upper or (kind == "ears" and name == "Angry_B"):
                    continue
                keys = [(0., 0.)] + [(p[0], p[i+1]) for p in upper[kind]["keys"]]
                key = "ParamJade" + prefix + side
                values[key] = values.get(key, 0) + curve(keys, seconds)
            for field, suffix in (("brows", "Y"), ("browAngles", "Angle")):
                key = f"ParamBrow{side}{suffix}"
                values[key] = values.get(key, 0) + amount * upper[field][i]
            key = f"ParamEye{side}Open"
            values[key] = values.get(key, 1) * (1 + amount * (upper["aperture"][i]-1))
    if name.startswith("Surprised_"):
        # Stop returning the ears to rest after the silent gasp.
        lift = ease((seconds-.17) / (.17 if name.endswith("_A") else .21))
        for i, side in enumerate("LR"):
            for field, control in (("fold", "Fold"), ("tips", "Twitch"), ("ears", "Follow")):
                values[f"ParamJadeEar{control}{side}"] = lift * held.get(field, (0, 0))[i]
    if name.startswith(("Sad_", "Angry_", "Serious_")):
        # The master contact line still smiles slightly at the most negative
        # native form. Pull the corners down locally in depth on these poses.
        intensity = {"Sad": 1., "Angry": .64, "Serious": .50}[name.split("_")[0]]
        values["mouthConcern"] = intensity * ease(-values.get("ParamMouthForm", 0) / .77)
    detail = {key: curve(keys, seconds) for key, keys in detail_curves(name).items()}
    if "depth" in detail:
        values["headDepth"] = detail["depth"]
    if "tear" in detail:
        values["tearGlint"] = detail["tear"] * ease((values.get("ParamEyeLOpen", 1) - .10) / .42)
    if "wide" in detail:
        opening = max(values.get("ParamMouthOpenY", 0), detail.get("restOpening", 0))
        values["ParamMouthOpenY"] = opening
        values["mouthQuietLine"] = 1 - ease(opening / .18)
        if "round" in detail:
            values["mouthRound"] = detail["round"] * ease(opening / .42)
        form = values.get("ParamMouthForm", 0)
        values["ParamMouthForm"] = -.70 + (form + .70) * ease(opening / .16)
        # Each iris follows its own aperture, just as on the mobile renderer.
        for side in "LR":
            values["irisSmall." + side] = detail["wide"] * ease(
                (values.get(f"ParamEye{side}Open", 1) - .08) / .65)
