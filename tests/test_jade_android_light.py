"""Offline native lighting and installer tests. No Android SDK or private workspace."""

import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
if (ROOT / "PREVIEW_NOT_FOR_PUBLICATION.txt").is_file() and not (ROOT / "android").exists():
    raise unittest.SkipTest("The isolated source preview intentionally excludes Android")

from android.jade.relight import android_model

MODEL = ROOT / "jade-modeling" / "3d" / "model" / "jade.glb"
UNLIT = "KHR_materials_unlit"


def decode(model):
    magic, version, length, size, tag = struct.unpack_from("<4sIII4s", model)
    assert (magic, version, length, tag) == (b"glTF", 2, len(model), b"JSON")
    return json.loads(model[20:20 + size]), model[28 + size:]


def example(mode="MASK", metallic=0, normals=True, stride=12):
    payload = struct.pack("<6f", 0, 1.066, .052, 0, 1, 0)
    attributes = {"POSITION": 0}
    if normals:
        attributes["NORMAL"] = 1
    doc = {
        "nodes": [{"mesh": 0, "name": "mouth | paint"}],
        "meshes": [{"primitives": [{"attributes": attributes, "material": 0}]}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": i * 12, "byteLength": 12, "byteStride": stride}
            for i in range(2)
        ],
        "accessors": [{"type": "VEC3", "componentType": 5126, "count": 1, "bufferView": i}
                      for i in range(2)],
        "materials": [{
            "alphaMode": mode, "extensions": {UNLIT: {}, "other": {}},
            "pbrMetallicRoughness": {"metallicFactor": metallic},
        }],
    }
    block = json.dumps(doc).encode()
    block += b" " * (-len(block) % 4)
    header = struct.pack("<4sIII4s", b"glTF", 2, 28 + len(block) + len(payload), len(block), b"JSON")
    return header + block + struct.pack("<I4s", len(payload), b"BIN\0") + payload


class AndroidRuntimeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("javac") and shutil.which("java"), "JDK unavailable")
    def test_room_light_and_package_update_offline(self):
        # The APK build runs these too. Keep them runnable without the Android
        # SDK, Filament, Live2D, a signing key or device permissions.
        app = ROOT / "android" / "jade"
        checks = ["LightProbeTest", "UpdatePackageTest", "MotionTurnsTest"]
        with tempfile.TemporaryDirectory(prefix="jade-android-") as classes:
            subprocess.run(
                ["javac", "-encoding", "UTF-8", "-sourcepath", app / "src", "-d", classes,
                 *(app / "test" / f"{name}.java" for name in checks)],
                check=True, timeout=60,
            )
            for name in checks:
                with self.subTest(suite=name):
                    subprocess.run(
                        ["java", f"-Djava.io.tmpdir={classes}", "-cp", classes,
                         f"fr.goldaj.jade.{name}"],
                        check=True, timeout=30,
                    )


class AndroidModelTests(unittest.TestCase):
    def test_mask_is_lit_and_collapsed_mouth_starts_facing_the_room(self):
        source = example()
        doc, payload = decode(android_model(source))
        self.assertEqual(doc["materials"][0]["extensions"], {"other": {}})
        self.assertEqual(decode(source)[1][:12], payload[:12])
        x, y, z = struct.unpack_from("<3f", payload, 12)
        self.assertAlmostEqual(math.hypot(x, y, z), 1., places=6)
        self.assertGreater(z, .9)
        self.assertLess(y, 0)

    def test_incompatible_export_requires_review(self):
        for source in (example("BLEND"), example(metallic=1), example(normals=False),
                       example(stride=24), example()[:-1]):
            with self.subTest(length=len(source)), self.assertRaises(ValueError):
                android_model(source)

    def test_published_model_preserves_shape_paint_rig_and_ink(self):
        source = MODEL.read_bytes()
        if source.startswith(b"version https://git-lfs.github.com/spec/"):
            self.skipTest("Jade GLB not fetched in this checkout")
        original, expected = decode(source)
        result, binary = decode(android_model(source))
        lit = 0
        for material in original["materials"]:
            if material.get("alphaMode") != "BLEND":
                del material["extensions"][UNLIT]
                if not material["extensions"]:
                    del material["extensions"]
                lit += 1
        self.assertEqual((lit, len(original["materials"])), (8, 9))
        self.assertEqual(result, original)
        # Replacing just the expected normal arrays must restore the exact
        # input bytes including every texture, skin weight and animation.
        restored = bytearray(binary)
        parts = {"brow.L", "brow.R", "head", "iris.L", "iris.R", "lid.L", "lid.R",
                 "mouth", "lips", "Larme", "neck", "torso"}
        for node in result["nodes"]:
            if node.get("name", "").split(" | ")[0] not in parts or "mesh" not in node:
                continue
            for primitive in result["meshes"][node["mesh"]]["primitives"]:
                accessor = result["accessors"][primitive["attributes"]["NORMAL"]]
                view = result["bufferViews"][accessor["bufferView"]]
                start = view.get("byteOffset", 0)
                region = slice(start, start + view["byteLength"])
                lengths = [math.hypot(*v) for v in struct.iter_unpack("<3f", binary[region])]
                self.assertLess(max(abs(n - 1) for n in lengths), .00001)
                restored[region] = expected[region]
        self.assertTrue(restored == expected, "changes outside the allowed normal arrays")


if __name__ == "__main__":
    unittest.main()
