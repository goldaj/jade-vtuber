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
from android.jade import garment_physics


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

    @unittest.skipUnless((ROOT / "jade-modeling").exists(), "No modeling assets in preview")
    def test_gestures_are_bound_to_the_exact_app_assets_and_export(self):
        def verify(*, atlas=b"test", moc=b"moc", missing=False):
            web = self.root / "src/jade_runtime/mobile_web"
            web.mkdir(exist_ok=True, parents=True)
            data = {"clips": dict(delivery.PILOTS), "export": hashlib.sha256(b"moc").hexdigest()}
            if missing:
                data["clips"].pop("victory")
            table = json.dumps(data).encode()
            (web / "r21-joints.json").write_bytes(table)
            (web / "r21-hands.png").write_bytes(b"test")
            stream = BytesIO()
            with zipfile.ZipFile(stream, "w") as archive:
                archive.writestr("assets/r21-hands.png", atlas)
                archive.writestr("assets/r21-joints.json", table)
                archive.writestr("assets/models/next/rig.moc3", moc)
                archive.writestr("assets/models/next/Jade.model3.json", '{"FileReferences":{"Moc":"rig.moc3"}}')
            with zipfile.ZipFile(stream) as archive, patch.object(delivery, "ROOT", self.root):
                return delivery.check_gestures(archive)

        self.assertEqual(verify(), len(delivery.PILOTS))
        for bad in ({"atlas": b"old"}, {"moc": b"old"}, {"missing": True}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify(**bad)

    @unittest.skipUnless((ROOT / "jade-modeling").exists(), "No modeling assets in preview")
    def test_mobile_hair_follows_the_correct_export_and_has_two_sides_and_back(self):
        def verify(moc=b"moc", stale=False, empty=False, back=None):
            table = json.loads((ROOT / "src/jade_runtime/mobile_web/r21-hair.json").read_bytes())
            table["export"] = hashlib.sha256(b"moc").hexdigest()
            if empty:
                next(p for p in table["panels"] if p["name"] == "BOB_LOCK_R")["probes"] = []
            rear = next(p for p in table["panels"] if p["name"] == "BOB_BACK")
            if back == "static":
                rear["weights"] = [0] * len(rear["weights"])
            elif back:
                rear["probes"] = [p for p in rear["probes"] if p["kind"] != back]
            web = self.root / "src/jade_runtime/mobile_web"
            web.mkdir(exist_ok=True, parents=True)
            data = json.dumps(table).encode()
            (web / "r21-hair.json").write_bytes(data)
            stream = BytesIO()
            with zipfile.ZipFile(stream, "w") as archive:
                archive.writestr("assets/r21-hair.json", b"old" if stale else data)
                archive.writestr("assets/models/next/rig.moc3", moc)
                archive.writestr("assets/models/next/Jade.model3.json", '{"FileReferences":{"Moc":"rig.moc3"}}')
            with zipfile.ZipFile(stream) as archive, patch.object(delivery, "ROOT", self.root):
                return delivery.check_hair(archive)

        self.assertEqual(verify(), 12)
        for bad in ({"moc": b"old"}, {"empty": True}, {"stale": True},
                    {"back": "guide"}, {"back": "free"}, {"back": "static"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                verify(**bad)

    def test_shared_garments_and_saved_cozy_profiles(self):
        files = {path.rsplit("/", 1)[1].split(".")[0]: json.loads(data)
                 for path, data in garment_physics.payload()}
        self.assertEqual(set(files), {"body", "hair-skirt", "A1", "A2", "B"})
        loose = files["hair-skirt"]["PhysicsSettings"]
        pose = files["body"]["PhysicsSettings"]
        self.assertTrue(all(g["Id"].startswith(("PhysicsR21Hair", "PhysicsR21Skirt")) for g in loose))
        self.assertEqual(set(garment_physics.outputs(pose)),
                         {"ParamJadeEarFollowL", "ParamJadeEarFollowR", "ParamJadeArmFollow"})
        body = loose + pose
        self.assertNotIn("Fps", files["hair-skirt"]["Meta"])
        self.assertNotIn("Fps", files["body"]["Meta"])
        for n, mode in enumerate(("A1", "A2", "B"), 1):
            cloth = files[mode]
            previous = ROOT / f"jade-modeling/recherche/hiver-v57/runtime/{mode}.physics3.json"
            groups = cloth["PhysicsSettings"]
            self.assertEqual(body + groups[:n], json.loads(previous.read_bytes())["PhysicsSettings"])
            self.assertEqual(groups[n:], files["B"]["PhysicsSettings"][3:])
            self.assertEqual(cloth["Meta"]["Fps"], 60)
            self.assertEqual(cloth["Meta"]["TotalOutputCount"], 8)
            self.assertEqual([x["Id"] for x in cloth["Meta"]["PhysicsDictionary"]],
                             [g["Id"] for g in groups])
            self.assertFalse(set(garment_physics.outputs(body)) & set(garment_physics.outputs(groups)))

    def test_garment_inventory_rejects_the_obsolete_second_rig(self):
        name = garment_physics.PREFIX + "body.physics3.json"
        with zipfile.ZipFile(BytesIO(), "w") as archive, patch.object(
                garment_physics, "payload", return_value=[(name, b"body")]):
            archive.writestr(name, b"body")
            self.assertEqual(garment_physics.check_garments(archive), 1)
            archive.writestr("assets/models/dynamic/Jade_Hiver_Etude.moc3", b"fixture")
            with self.assertRaisesRegex(ValueError, "Unexpected garment"):
                garment_physics.check_garments(archive)
