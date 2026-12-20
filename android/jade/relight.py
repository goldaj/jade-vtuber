"""Lighting-only copy of Jade for Filament. Keep the web model unlit and untouched."""

import json
import math
import struct

_VECTOR = struct.Struct("<3f")
_FACE = {
    "head | paint", "brow.L | paint", "brow.R | paint",
    "iris.L | paint", "iris.R | paint", "lid.L | paint", "lid.R | paint",
    "lips | paint", "mouth | paint", "Larme | paupière gauche",
}
_COLLAR = {"neck | paint", "torso | paint"}


def _smooth(low, high, value):
    t = min(1., max(0., (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def _unit(vector):
    length = math.hypot(*vector)
    return tuple(value / length for value in vector)


def _normal(name, position, normal):
    """Match the light across paint layers, in the bind pose and in metres."""
    x, y, z = position
    x -= .00065
    if name in _FACE:
        # A soft ellipsoid is shared by the face and its moving decals. Blend
        # back to the sculpt towards the silhouette and underside of the chin.
        # Collapsed morphs (mouth, tear, eyelids) were exported with normals
        # pointing straight up. They must use the face field even as they open.
        weight = _smooth(-.029, .008, z) * _smooth(1.040, 1.055, y)
        if normal[1] > .9999 and name != "head | paint":
            weight = 1.
        else:
            weight *= .89
        target = (1.38 * x, .72 * (y - 1.112), z + .036)
    else:
        # The upper few millimetres of the chest overlap the neck. Use a
        # common slope there. Leave the garment, sleeves and folds alone.
        weight = (_smooth(.986, 1.001, y) * (1 - _smooth(1.007, 1.022, y))
                  * _smooth(-.009, .008, z) * (1 - _smooth(.026, .052, abs(x))))
        target = (x * 13, .43, 1.)
    if weight <= 0:
        return normal
    return _unit(tuple(n + weight * (t - n) for n, t in zip(normal, _unit(target))))


def _vectors(document, index):
    # Only the current exporter layout is editable. Fail on interleaving or
    # quantisation instead of accidentally overwriting a UV or morph buffer.
    accessor = document["accessors"][index]
    view = document["bufferViews"][accessor["bufferView"]]
    if (accessor["type"] != "VEC3" or accessor["componentType"] != 5126
            or "sparse" in accessor or accessor.get("byteOffset", 0)
            or view.get("byteStride", _VECTOR.size) != _VECTOR.size or view["buffer"] != 0
            or view["byteLength"] != accessor["count"] * _VECTOR.size):
        raise ValueError("Format des normales de Jade inattendu")
    return view.get("byteOffset", 0) + 8, accessor["count"]


def _match_paint(document, binary):
    size, tag = struct.unpack_from("<I4s", binary)
    if tag != b"BIN\0" or size != len(binary) - 8:
        raise ValueError("Bloc binaire GLB de Jade inattendu")
    for node in document["nodes"]:
        name = node.get("name")
        if name not in _FACE and name not in _COLLAR:
            continue
        mesh = document["meshes"][node["mesh"]]
        for primitive in mesh["primitives"]:
            attributes = primitive["attributes"]
            points, count = _vectors(document, attributes["POSITION"])
            normals, n = _vectors(document, attributes["NORMAL"])
            if count != n or any("NORMAL" in entry for entry in primitive.get("targets", [])):
                raise ValueError("Vérifier les normales animées de Jade")
            for i in range(count):
                point = _VECTOR.unpack_from(binary, points + i * _VECTOR.size)
                offset = normals + i * _VECTOR.size
                old = _VECTOR.unpack_from(binary, offset)
                _VECTOR.pack_into(binary, offset, *_normal(name, point, old))


def android_model(source: bytes) -> bytes:
    """Use lit surfaces in the APK. Preserve the ink outline, all vertices, UVs and animations."""
    magic, version, length, size, tag = struct.unpack_from("<4sIII4s", source)
    if (magic, version, length, tag) != (b"glTF", 2, len(source), b"JSON") or size % 4:
        raise ValueError("En-tête GLB de Jade inattendu")
    gltf = json.loads(source[20:20 + size])
    unlit = "KHR_materials_unlit"
    lit = set()
    for i, material in enumerate(gltf["materials"]):
        # The eyelids and lips include pixels of the painted skin. They have
        # to receive the same light as the face. Keep the fine ink line unlit.
        if material.get("alphaMode", "OPAQUE") == "BLEND":
            continue
        extensions = material.get("extensions", {})
        if unlit in extensions:
            del extensions[unlit]
            if not extensions:
                del material["extensions"]
        pbr = material["pbrMetallicRoughness"]
        if (pbr.get("metallicFactor", 1) != 0
                or pbr.get("baseColorFactor", [1] * 4) != [1] * 4):
            raise ValueError("Vérifier la teinte des matériaux éclairés de Jade")
        lit.add(i)
    for mesh in gltf["meshes"]:
        for primitive in mesh["primitives"]:
            if primitive.get("material") in lit and "NORMAL" not in primitive["attributes"]:
                raise ValueError("Normales manquantes pour l’éclairage de Jade")
    if not lit:
        raise ValueError("Aucune surface à éclairer")
    block = json.dumps(gltf, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    block += b" " * (-len(block) % 4)
    rest = bytearray(source[20 + size:])
    _match_paint(gltf, rest)
    return struct.pack("<4sIII4s", magic, version, 20 + len(block) + len(rest),
                       len(block), tag) + block + rest
