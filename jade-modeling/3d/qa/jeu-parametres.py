"""Generate isolated Cubism/GLB stimuli for a like-for-like visual review of Jade's movement."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45"
P = "Param"


def stimuli():
    poses = {"repos": {}}
    for axis in "XY":
        for letter, val in (("moins", -1), ("plus", 1)):
            poses[f"regard-{axis}-{letter}"] = {P + "EyeBall" + axis: val}
    for tag, val in (("fermee", 0), ("mi", .5), ("ouverte", 1)):
        for form, weight in (("triste", -1), ("neutre", 0), ("sourire", 1)):
            poses[f"bouche-{tag}-{form}"] = {P + "MouthOpenY": val, P + "MouthForm": weight}
    for side in "LR":
        poses["refus-" + side] = {P + "JadeRefusalLid" + side: 1}
        for letter, val in (("moins", -1), ("plus", 1)):
            poses[f"frange-{side}-{letter}"] = {P + "JadeHairBangCenter" + side: val}
    poses["refus-ensemble"] = {P + "JadeRefusalLidL": 1, P + "JadeRefusalLidR": 1}
    for hair in ("Ahoge", "BackTips"):
        for letter, val in (("moins", -1), ("plus", 1)):
            poses[f"{hair}-{letter}"] = {P + "JadeHair" + hair: val}
    poses["parole-clin"] = {
        P + "EyeROpen": 0, P + "MouthOpenY": .5, P + "MouthForm": .75, P + "EyeBallX": .7,
        P + "AngleX": 12, P + "JadeHairBangCenterL": .45,
    }
    return poses


def render_native(poses, tools, core, out, motion):
    sys.path.insert(0, str(tools.resolve()))
    sys.path.insert(0, str(motion.resolve()))
    from bake import Curve
    from render_jade_art_review import CoreModel, render, with_bg
    data = json.loads((PACKAGE / "Jade_r21_mobile.model3.json").read_bytes())["FileReferences"]
    model = CoreModel(PACKAGE / data["Moc"], core)
    textures = [np.asarray(Image.open(PACKAGE / name).convert("RGBA")) for name in data["Textures"]]
    crop = np.array([1240, 50, 2600, 1500])
    for label, state in poses.items():
        draws, _ = model.drawables(state)
        img, _ = render(draws, textures, crop, .5)
        with_bg(img, "#f6f0e9").save(out / (label + ".png"))
    snapshots = out.parent / "motions"
    snapshots.mkdir(exist_ok=True)
    for label, group, time in (("clin", "Playful", .40), ("oreille-R", "Curious", .48),
                               ("oreille-L", "Curious", 1.28), ("surprise-A", "Surprised", .40)):
        file = data["Motions"][group][0]["File"]
        clip = json.loads((PACKAGE / file).read_bytes())
        state = {curve["Id"]: Curve(curve, clip["Meta"]["AreBeziersRestricted"]).sample(time)
                 for curve in clip["Curves"] if curve["Target"] == "Parameter"}
        draws, _ = model.drawables(state)
        img, _ = render(draws, textures, crop, .5)
        with_bg(img, "#f6f0e9").save(snapshots / (label + ".png"))


def prepare_glb(poses, asset, motion, out):
    sys.path.insert(0, str(motion.resolve()))
    from bake import Glb, bake_clip
    from retarget import bind
    model = Glb(asset)
    frames = list(poses.items())
    params = sorted({key for _, values in frames for key in values})
    registry = json.loads((ROOT / "3d/reference/r21-channels.json").read_bytes())["channels"]
    curves = []
    for key in params:
        default = registry[key]["default"]
        segments = [0, frames[0][1].get(key, default)]
        for i, (_, state) in enumerate(frames[1:], 1):
            segments.extend([0, i, state.get(key, default)])
        curves.append({"Target": "Parameter", "Id": key, "Segments": segments})
    stimulus = {"Version": 3, "Meta": {"Duration": len(frames) - 1, "Fps": 2, "Loop": False},
                "Curves": curves}
    content = json.dumps(stimulus).encode("utf-8")
    name = "QA_Parametres_Isoles"
    clip = bake_clip(model, bind(model.gltf), name, "QA-generated.motion3.json", content)
    model.gltf.setdefault("animations", []).append(clip)
    model.save(out / "epreuve.glb")
    plan = {"sourceSha256": hashlib.sha256(asset.read_bytes()).hexdigest(), "clip": name,
            "frames": [{"name": label, "time": i, "values": state} for i, (label, state) in enumerate(frames)],
            "mapping": clip["extras"]}
    (out / "epreuve.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--motion", type=Path, default=ROOT / "3d/motion")
    parser.add_argument("--native-tools", type=Path)
    parser.add_argument("--core", type=Path)
    parser.add_argument("--portraits", action="store_true", help="use the frontal torso and two turned-head drawing poses")
    args = parser.parse_args()
    if bool(args.native_tools) != bool(args.core):
        parser.error("--native-tools and --core must be supplied together")
    args.out.mkdir(parents=True, exist_ok=True)
    poses = ({"repos": {}, "tourne-gauche": {"ParamAngleX": -30, "ParamMouthOpenY": .35, "ParamMouthForm": .45},
              "tourne-droite": {"ParamAngleX": 30}, "parole-clin": stimuli()["parole-clin"]}
             if args.portraits else stimuli())
    if args.native_tools:
        native = args.out / "moc3"
        native.mkdir(exist_ok=True)
        render_native(poses, args.native_tools, args.core, native, args.motion)
    prepare_glb(poses, args.asset, args.motion, args.out)
