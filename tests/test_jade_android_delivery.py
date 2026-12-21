"""Offline release checks with a synthetic update and no Android SDK."""

import hashlib
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
if (ROOT / "PREVIEW_NOT_FOR_PUBLICATION.txt").is_file() and not (ROOT / "android").exists():
    raise unittest.SkipTest("The isolated source preview intentionally excludes Android")

from android.jade import check_delivery as delivery
from android.jade import dynamic_outfit


class AndroidDeliveryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        folder = self.root / "android"
        folder.mkdir()
        data = bytes(range(256)) * 1200 + b"x"
        digest = hashlib.sha256(data).hexdigest()
        (folder / f"Jade-{digest}.apk").write_bytes(data)
        self.pointer = folder / "jade-android.json"
        self.offer = dict(version="2.2.0", code=7, size=len(data), sha256=digest, certificate="a" * 64)
        self.pointer.write_text(json.dumps(self.offer), encoding="utf-8")
        self.package = delivery.Companion.current(self.root)
        self.assertIsNotNone(self.package)

    async def test_resumes_across_chunks_with_odd_file_size(self):
        await delivery.check_download(self.root, self.package)

    async def test_rejects_replaced_package_and_stale_offer(self):
        self.package.path.write_bytes(b"!" * self.package.size)
        with self.assertRaisesRegex(ValueError, "HEAD"):
            await delivery.check_download(self.root, self.package)
        self.offer["version"] = "2.3.0"
        self.pointer.write_text(json.dumps(self.offer), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "announcement"):
            await delivery.check_download(self.root, self.package)

    def test_detects_asset_drift_even_if_the_manifest_is_identical(self):
        source = self.root / "coat.png"
        source.write_bytes(b"green")
        files = {"coat.png": (source, self.root)}
        model = {"FileReferences": {"Textures": ["coat.png"]}}
        with zipfile.ZipFile(BytesIO(), "w") as archive, \
                patch.object(delivery, "read_manifest", return_value=(None, "")), \
                patch.object(delivery, "inventory", return_value=(files, model)):
            archive.writestr("assets/models/next/Jade.model3.json", json.dumps(model))
            archive.writestr("assets/models/next/coat.png", source.read_bytes())
            self.assertEqual(delivery.check_artwork(archive), 1)
            source.write_bytes(b"black")
            with self.assertRaisesRegex(ValueError, "coat.png"):
                delivery.check_artwork(archive)

    def test_refuses_unlisted_model_files_and_private_material_anywhere(self):
        for path in ("assets/models/next/other.png", "assets/Jade_local/texture.png",
                     "res/raw/jade_local.png", "assets/outfit-local.json"):
            with self.subTest(path=path), zipfile.ZipFile(BytesIO(), "w") as archive, \
                    patch.object(delivery, "read_manifest", return_value=(None, "")), \
                    patch.object(delivery, "inventory", return_value=({}, {})):
                archive.writestr("assets/models/next/Jade.model3.json", "{}")
                archive.writestr(path, b"fixture")
                with self.assertRaisesRegex(ValueError, "Unexpected r21 files|Private outfit"):
                    delivery.check_artwork(archive)

    def test_only_textile_groups_are_substepped(self):
        study = dynamic_outfit.STUDY
        base = json.loads((study / "profil.json").read_bytes())
        manifest = ROOT / base["manifest"]
        refs = json.loads(manifest.read_bytes())["FileReferences"]
        original = json.loads((manifest.parent / refs["Physics"]).read_bytes())
        for count, name in enumerate(("A1", "A2", "B"), 1):
            source = json.loads((study / "runtime" / f"{name}.physics3.json").read_bytes())
            isolated = json.loads(dynamic_outfit.textile_physics(original, source, count))
            self.assertEqual(isolated["PhysicsSettings"], source["PhysicsSettings"][15:])
            meta = isolated["Meta"]
            self.assertEqual((meta["Fps"], meta["PhysicsSettingCount"]), (60, count))
            self.assertEqual(len(meta["PhysicsDictionary"]), count)
            self.assertEqual((meta["TotalInputCount"], meta["TotalOutputCount"], meta["VertexCount"]),
                             (3 * count, 3, 2 * count))
            source["PhysicsSettings"][-1]["Output"][0]["Destination"]["Id"] = "ParamJadeOutfit"
            with self.assertRaisesRegex(ValueError, "textile channels"):
                dynamic_outfit.textile_physics(original, source, count)

    def test_test_outfit_has_an_exclusive_inventory(self):
        name = dynamic_outfit.PREFIX + "texture_04.png"
        with zipfile.ZipFile(BytesIO(), "w") as archive, \
                patch.object(dynamic_outfit, "payload", return_value=[(name, b"knit")]):
            archive.writestr(name, b"knit")
            self.assertEqual(dynamic_outfit.check_dynamic(archive), 1)
            archive.writestr(dynamic_outfit.PREFIX + "source.psd", b"fixture")
            with self.assertRaisesRegex(ValueError, "Unexpected Test dynamique"):
                dynamic_outfit.check_dynamic(archive)
