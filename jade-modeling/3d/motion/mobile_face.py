"""Read the salon's numeric art directions during the offline bake.

The motion3 files alone do not describe the wink, refusal or speech holds.
Read only the data literals. Never run the avatar/player in a build.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

AVATAR = Path(__file__).resolve().parents[3] / "src/jade_runtime/mobile_web/avatar.js"


def _table(source, name):
    start, end = ("[", "]") if name == "R21_EAR_BREATH" else ("{", "}")
    literal = re.search(rf"^  const {name} = ({re.escape(start)}.*?^  {re.escape(end)});", source, re.M | re.S)
    if not literal:
        raise ValueError(f"Missing mobile drawing table {name} in {AVATAR.name}")
    # Input grammar is intentionally limited to objects of numbers, names, arrays
    # and null. Reject functions and expressions if the source format changes.
    data = re.sub(r"([,{]\s*)(\w+)\s*:", r'\1"\2":', literal[1])
    data = re.sub(r"(?<!\d)\.(\d)", r"0.\1", data)
    data = re.sub(r",\s*([}\]])", r"\1", data)
    return json.loads(data)


@lru_cache(None)
def ear_response():
    source = AVATAR.read_text(encoding="utf-8")
    rest = re.search(r"^  const EAR_BREATH_REST = ([\d.]+);", source, re.M)
    ears = _table(source, "R21_EAR_BREATH")
    if rest is None or {ear["id"] for ear in ears} != {"ParamJadeEarFollowL", "ParamJadeEarFollowR"}:
        raise ValueError("Missing r21 ear breathing controls")
    return float(rest[1]), ears


@lru_cache(None)
def tables():
    source = AVATAR.read_text(encoding="utf-8")
    return tuple(_table(source, name) for name in ("R21_ACCENT_TIMING", "R21_UPPER_FACE", "R21_HELD_FACE"))


@lru_cache(None)
def mobile_face(name):
    """Return timing overrides, additional controls and a speech destination."""
    if not name.endswith(("_A", "_B")):
        return {}, {}, {}
    timing, overlay, held = tables()
    intent, index = name[:-2].lower(), int(name[-1] == "B")
    upper = overlay.get(intent, {})
    if upper.get("index") != index:
        upper = {}
    return timing.get(intent, (None, None))[index] or {}, upper, held[intent][index]

@lru_cache(None)
def details():
    return _table(AVATAR.with_name("r21-face-details.js").read_text(encoding="utf-8"), "directions")


def detail_curves(name):
    if not name.endswith(("_A", "_B")):
        return {}
    return details().get(name[:-2].lower(), (None, None))[int(name.endswith("_B"))] or {}
