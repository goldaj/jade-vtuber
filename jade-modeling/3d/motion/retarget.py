"""Transfer a frame of r21 parameter values to the neutral Jade glTF rig.

The inputs are the final Cubism values for the frame. Offsets below are in
metres or degrees in Jade's bind-pose frame: +X anatomical left, +Y up, +Z
forward. Transforming them into each parent's local basis preserves bone roll.
"""
import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable


IDENTITY = (0, 0, 0, 1)


def product(a, b):
    x, y, z, w = a
    i, j, k, r = b
    return (w*i + x*r + y*k - z*j, w*j - x*k + y*r + z*i,
            w*k + x*j - y*i + z*r, w*r - x*i - y*j - z*k)


def inverse(q):
    return (-q[0], -q[1], -q[2], q[3])


def rotate(q, vector):
    return product(product(q, (*vector, 0)), inverse(q))[:3]


def minus(a, b):
    return tuple(x-y for x, y in zip(a, b))


def aim(source, destination):
    """Shortest rotation between the two nearby hip/knee or knee/ankle directions."""
    ax, ay, az = source
    bx, by, bz = destination
    dot = sum(x*y for x, y in zip(source, destination))
    q = (ay*bz-az*by, az*bx-ax*bz, ax*by-ay*bx, math.hypot(*source)*math.hypot(*destination)+dot)
    norm = math.hypot(*q)
    if norm < 1e-10:
        raise ValueError("Degenerate leg segment or reversed knee axis")
    return tuple(c/norm for c in q)


def rotation(angles):
    q = IDENTITY
    for axis, degrees in enumerate(angles):
        half = math.radians(degrees) / 2
        vector = [0.0, 0.0, 0.0, math.cos(half)]
        vector[axis] = math.sin(half)
        q = product(q, vector)
    return q


# Each tuple describes an r21 parameter and its XYZ response in the rest pose.
BONES = {
    ("head", "rotation"): {"ParamAngleX": (0, 1, 0), "ParamAngleY": (-1, 0, 0),
                           "ParamAngleZ": (0, 0, -.5), "ParamJadeIdleLean": (0, 0, -8)},
    ("chest", "rotation"): {"ParamBodyAngleX": (0, 1, 0), "ParamBodyAngleZ": (0, 0, -.18)},
    ("hips", "translation"): {"ParamJadeWeightShift": (.038, 0, 0)},
    ("chest", "translation"): {"ParamBreath": (0, .0023, .001)},
    ("neck", "translation"): {"breathShoulders": (0, -.0023, -.001),
                              "breathNeck": (0, .0015, .00045)},
    ("skirt", "rotation"): {"ParamJadeSkirtSway": (0, 0, 3.2)},
}
for side, sign in (("L", 1), ("R", -1)):
    BONES[(f"ear.{side}", "rotation")] = {
        f"ParamJadeEarTwitch{side}": (0, 0, 2.3 * sign),
        f"ParamJadeEarFollow{side}": (0, 0, 3.8 if side == "L" else -9.2),
        f"ParamJadeEarFold{side}": (0, 0, -28 if side == "L" else 26.4),
    }
    BONES[(f"hair.{side}", "rotation")] = {f"ParamJadeHairLock{side}": (0, 0, 7)}
    BONES[(f"brow.{side}", "translation")] = {f"ParamBrow{side}Y": (0, .006, 0)}
    BONES[(f"brow.{side}", "rotation")] = {f"ParamBrow{side}Angle": (0, 0, -17.5 if side == "L" else 13.65)}


# Positive/negative controls select separate, artist-calibrated shapes.
MORPHS = {
    "breathAbdomen": ("breathAbdomen", 0, 1),
    "breathRibs": ("breathRibs", 0, 1),
    "breathHair": ("breathHair", 0, 1),
    "breathTip": ("breathTip", 0, 1),
    "breathShoulders": ("breathShoulders", 0, 1),
    "fringeFlexQuick": ("fringeFlexQuick", 0, 1),
    "fringeFlexTrailing": ("fringeFlexTrailing", 0, 1),
    "mouthRound": ("mouthRound", 0, 1),
    "mouthQuietLine": ("mouthQuietLine", 0, 1),
    "tearGlint": ("tearGlint", 0, 1),
    "blinkLeft": ("ParamEyeLOpen", 1, -1), "blinkRight": ("ParamEyeROpen", 1, -1),
    "mouthOpen": ("ParamMouthOpenY", 0, 1),
    "mouthGather": ("ParamMouthOpenY", 0, 1),
    "mouthConcern": ("mouthConcern", 0, 1),
    "mouthRestHide": ("ParamMouthOpenY", 0, 1),
    "mouthSealSmile": ("ParamMouthForm", 0, 1), "mouthSealFrown": ("ParamMouthForm", 0, -1),
    "mouthSealQuiet": ("mouthQuietLine", 0, 1),
    "mouthSmile": ("ParamMouthForm", 0, 1), "mouthFrown": ("ParamMouthForm", 0, -1),
    "gazeLeft": ("ParamEyeBallX", 0, -1), "gazeRight": ("ParamEyeBallX", 0, 1),
    "gazeDown": ("ParamEyeBallY", 0, -1), "gazeUp": ("ParamEyeBallY", 0, 1),
    "lidWideLeft": ("irisSmall.L", 0, 1),
    "lidWideRight": ("irisSmall.R", 0, 1),
    "refusalLeft": ("ParamJadeRefusalLidL", 0, 1),
    "refusalRight": ("ParamJadeRefusalLidR", 0, 1),
}
for target, parameter in {
    "hairCenterLeft": "ParamJadeHairBangCenterL",
    "hairCenterRight": "ParamJadeHairBangCenterR",
    "hairAhoge": "ParamJadeHairAhoge",
    "hairBackTips": "ParamJadeHairBackTips",
}.items():
    MORPHS[target + "Positive"] = (parameter, 0, 1)
    MORPHS[target + "Negative"] = (parameter, 0, -1)



MOUTH_OPENING = ((0, 0), (.15, .116), (.25, .205), (.5, .47), (.75, .73), (1, 1))


def eye_opening(value):
    # On the original 2D rig the open iris disappears between .25 and
    # .05. Shut the last slit on the same interval on the 3D eyelid.
    left = min(1., max(0., value))
    t = min(1., max(0., (left-.05)/.20))
    return left*t*t*(3-2*t)


def mouth_gather(value):
    # The neutral r21 mouth contracts between contact and a wide vowel.
    def ramp(x):
        t = min(1.,max(0.,x))
        return t*t*(3-2*t)
    return ramp((value-.055)/.225) * (1-ramp((value-.35)/.65))


def mouth_open_weight(value):
    for (x0, y0), (x1, y1) in zip(MOUTH_OPENING, MOUTH_OPENING[1:]):
        if value <= x1:
            return y0 + (y1 - y0) * max(0, value - x0) / (x1 - x0)
    return 1


@dataclass
class Track:
    node: int
    path: str
    parameters: set
    sample: Callable


def leg_tracks(side, joints, parents, world):
    """Recover local TRS from a moving hip/knee and a world-locked ankle.

    The lateral and vertical knee offsets come from the r21 native mesh near
    its knee. Small changes of joint separation are absorbed at the joint,
    as in the drawing; the foot retains its whole neutral world transform.
    """
    upper, lower, foot = (joints[f"{part}.{side}"] for part in ("upperLeg", "lowerLeg", "foot"))
    if (parents.get(upper), parents.get(lower), parents.get(foot)) != (joints["hips"], upper, lower):
        raise ValueError(f"Unexpected hipÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“kneeÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“ankle hierarchy on side {side}")
    u, uq, us = world(upper)
    k, kq, ks = world(lower)
    f, fq, _ = world(foot)
    pelvis_q = world(joints["hips"])[1]
    relax_id = f"ParamJadeLegRelax{side}"
    sign = 1 if side == "L" else -1

    @lru_cache(maxsize=2048)
    def pose(shift, relax):
        hip = (u[0]+.038*shift, u[1], u[2])
        knee_x, knee_y = (.015, .0006) if side == "L" else (.022, -.0045)
        knee = (k[0]+knee_x*shift-sign*.0106*relax, k[1]+knee_y*shift-.0032*relax, k[2])
        thigh, shin = minus(knee, hip), minus(f, knee)
        upper_q = product(aim(minus(k, u), thigh), uq)
        lower_q = product(aim(minus(f, k), shin), kq)
        return (
            product(inverse(pelvis_q), upper_q),
            tuple(x/us for x in rotate(inverse(upper_q), thigh)),
            product(inverse(upper_q), lower_q),
            tuple(x/ks for x in rotate(inverse(lower_q), shin)),
            product(inverse(lower_q), fq),
        )

    bindings = [(upper, "rotation"), (lower, "translation"), (lower, "rotation"),
                (foot, "translation"), (foot, "rotation")]
    tracks = []
    for i, (node, path) in enumerate(bindings):
        def sample(values, index=i):
            return pose(values.get("ParamJadeWeightShift", 0), values.get(relax_id, 0))[index]
        tracks.append(Track(node, path, {"ParamJadeWeightShift", relax_id}, sample))
    return tracks


def bind(gltf):
    nodes = gltf["nodes"]
    parents = {child: i for i, n in enumerate(nodes) for child in n.get("children", [])}
    joints = {i for skin in gltf.get("skins", []) for i in skin["joints"]}
    by_name = {}
    for i in joints:
        name = nodes[i].get("name")
        if name in by_name:
            raise ValueError(f"Ambiguous joint name {name!r}")
        by_name[name] = i
    leg_names = [f"{part}.{side}" for side in ("L", "R") for part in ("upperLeg", "lowerLeg", "foot")]
    for required in ("head", "chest", "spine", "hips", "ear.L", "ear.R", *leg_names):
        if required not in by_name:
            raise ValueError(f"Jade rig missing joint {required!r}")

    @lru_cache(None)
    def world(index):
        if index is None:
            return (0, 0, 0), IDENTITY, 1
        n = nodes[index]
        if "matrix" in n:
            raise ValueError(f"Export neutral joints and ancestors as TRS: {n.get('name')}")
        s = n.get("scale", [1, 1, 1])
        if s[0] <= 0 or max(s) - min(s) > 1e-5:
            raise ValueError(f"Apply non-uniform armature scale: {n.get('name')}")
        parent_t, parent_q, parent_scale = world(parents.get(index))
        delta = rotate(parent_q, n.get("translation", (0, 0, 0)))
        pos = tuple(a + parent_scale*b for a, b in zip(parent_t, delta))
        return pos, product(parent_q, n.get("rotation", IDENTITY)), s[0] * parent_scale

    def bone_sampler(index, path, mapping):
        _, parent, scale = world(parents.get(index))
        node = nodes[index]
        rest_q = node.get("rotation", IDENTITY)
        rest_t = node.get("translation", (0, 0, 0))

        def sample(values):
            delta = [0.0, 0.0, 0.0]
            for key, xyz in mapping.items():
                value = values.get(key, 0)
                # The native raised ear turns about 15Ãƒâ€šÃ‚Â°, the lowered ear 26ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“28Ãƒâ€šÃ‚Â°.
                if key.startswith("ParamJadeEarFold") and value < 0:
                    value *= 15 / abs(xyz[2])
                if key.startswith("ParamBrow") and key.endswith("Y") and value < 0:
                    value *= 1.65
                for j, coefficient in enumerate(xyz):
                    delta[j] += value * coefficient
            if path == "translation":
                local = rotate(inverse(parent), delta)
                return tuple(start + change/scale for start, change in zip(rest_t, local))
            local = product(product(inverse(parent), rotation(delta)), parent)
            result = product(local, rest_q)
            norm = math.sqrt(sum(x*x for x in result))
            return tuple(x/norm for x in result)

        return sample

    tracks = []
    for (name, path), mapping in BONES.items():
        if name in by_name:
            i = by_name[name]
            tracks.append(Track(i, path, set(mapping), bone_sampler(i, path, mapping)))

    head = by_name["head"]
    rest_scale = nodes[head].get("scale", (1, 1, 1))

    def head_scale(values):
        factor = 1 + .036 * values.get("headDepth", 0)
        return tuple(component * factor for component in rest_scale)

    tracks.append(Track(head, "scale", {"headDepth"}, head_scale))
    for side in ("L", "R"):
        tracks.extend(leg_tracks(side, by_name, parents, world))

    for i, node in enumerate(nodes):
        if "mesh" not in node:
            continue
        mesh = gltf["meshes"][node["mesh"]]
        names = mesh.get("extras", {}).get("targetNames", [])
        controls = [(j, name, MORPHS[name]) for j, name in enumerate(names) if name in MORPHS]
        if "irisSmall" in names:
            sides = [side for side, blink in (("L", "blinkLeft"), ("R", "blinkRight")) if blink in names]
            if len(sides) != 1:
                raise ValueError(f"Iris must specify its own blink side on {node.get('name')}")
            controls.append((names.index("irisSmall"), "irisSmall", ("irisSmall." + sides[0], 0, 1)))
        if not controls:
            continue
        weights = node.get("weights", mesh.get("weights", [0.0] * len(names)))
        if len(weights) != len(names):
            raise ValueError(f"Morph target count differs from weights on {node.get('name')}")

        def morph_sample(values, rest=weights, channels=controls,
                         rest_lips="mouthRestHide" in names, open_lips="mouthOpen" in names):
            result = list(rest)
            opening = values.get("ParamMouthOpenY", 0)
            rest_hide = max(0, min(1, opening / .09))
            for j, name, (key, neutral, gain) in channels:
                weight = rest[j] + gain * (values.get(key, neutral) - neutral)
                if name in ("blinkLeft", "blinkRight"):
                    weight = 1 - eye_opening(1 - weight)
                elif name in ("refusalLeft", "refusalRight"):
                    # Preserve contact. Tension deforms only the remaining
                    # open part of the upper eyelid, including mid-wink.
                    eye = "ParamEyeLOpen" if name == "refusalLeft" else "ParamEyeROpen"
                    weight *= eye_opening(values.get(eye, 1))
                elif name == "mouthConcern":
                    weight *= (1 - rest_hide) if rest_lips else 1 - .58 * opening
                elif name == "mouthOpen":
                    weight = mouth_open_weight(opening)
                elif name == "mouthGather":
                    weight = mouth_gather(opening) * (1 - values.get("mouthRound", 0))
                elif name == "mouthRestHide":
                    weight = rest_hide
                elif name.startswith("mouthSeal") or (rest_lips and name in ("mouthSmile", "mouthFrown", "mouthQuietLine")):
                    weight *= 1 - rest_hide
                elif open_lips and name in ("mouthSmile", "mouthFrown"):
                    jaw = max(0, min(1, opening))
                    # The 2D lip corners move 6 px at half aperture and
                    # about 9 px at full aperture. Keep ink hidden at contact.
                    weight *= jaw * (1.68 - .68 * jaw)
                minimum = -1 if name in ("fringeFlexQuick", "fringeFlexTrailing") else 0
                result[j] = max(minimum, min(1, weight))
            return result

        tracks.append(Track(i, "weights", {cfg[0] for _, _, cfg in controls} |
                            ({"ParamMouthOpenY"} if "mouthRestHide" in names else set()), morph_sample))
    return tracks
