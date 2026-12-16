"""Private PWA r21 routes use synthetic bundles only; no renderer or API."""
import asyncio
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from src.jade_runtime.config import Settings
from src.jade_runtime.mobile_gateway import AR_MODEL_ROUTE, MobileGateway


def bundle(path: Path, tag: bytes = b"next") -> dict:
    path.mkdir(parents=True)
    (path / "textures").mkdir()
    (path / "Jade.moc3").write_bytes(b"MOC3" + tag)
    (path / "textures/texture.png").write_bytes(b"\x89PNG\r\n\x1a\n" + tag)
    model = {"Version": 3, "FileReferences": {
        "Moc": "Jade.moc3", "Textures": ["textures/texture.png"]}}
    write_manifest(path, model)
    return model


def write_manifest(path: Path, model: dict) -> None:
    (path / "Jade.model3.json").write_text(json.dumps(model), encoding="utf-8")


class ModelSlotConfigurationTests(unittest.TestCase):
    def test_second_model_can_be_overridden_explicitly(self):
        self.assertEqual(Settings().mobile_second_model_dir, "")
        with patch("src.jade_runtime.config.environ", side_effect=lambda name, default="": default):
            self.assertEqual(Settings.load().mobile_second_model_dir, "")
        with patch("src.jade_runtime.config.environ", side_effect=lambda name, default="": (
                "  /private/future-model  " if name == "JADE_MOBILE_SECOND_MODEL_DIR" else default)):
            self.assertEqual(Settings.load().mobile_second_model_dir, "/private/future-model")


class MobileModelSlotTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.r21 = self.root / "r21-native"
        built_in = patch("src.jade_runtime.mobile_gateway.R21_MODEL", self.r21)
        built_in.start()
        self.addCleanup(built_in.stop)
        self.gateway = MobileGateway(
            SimpleNamespace(), SimpleNamespace(), token="x" * 40,
            owner_login="owner@example.test", model_dir=self.root / "unused-model-slot")
        self.server = await asyncio.start_server(self.gateway._accept, "127.0.0.1", port=0)
        self.port = self.server.sockets[0].getsockname()[1]

    async def asyncTearDown(self):
        self.server.close()
        await self.server.wait_closed()
        if self.gateway.connections:
            await asyncio.gather(*self.gateway.connections, return_exceptions=True)

    async def request(self, path: str, *, owner="owner@example.test", bearer=False, byte_range=None):
        reader, writer = await asyncio.open_connection("127.0.0.1", self.port)
        headers = [f"GET {path} HTTP/1.1", f"Host: 127.0.0.1:{self.port}"]
        if owner is not None:
            headers.append(f"Tailscale-User-Login: {owner}")
        if bearer:
            headers.append("Authorization: Bearer " + "x" * 40)
        if byte_range is not None:
            headers.append("Range: " + byte_range)
        writer.write(("\r\n".join(headers) + "\r\n\r\n").encode("ascii"))
        await writer.drain()
        raw = await asyncio.wait_for(reader.read(), 5)
        writer.close()
        await writer.wait_closed()
        head, body = raw.split(b"\r\n\r\n", 1)
        return int(head.split()[1]), body, head

    async def catalogue(self):
        status, body, headers = await self.request("/assets/avatar-models.json")
        self.assertEqual(status, 200)
        self.assertIn(b"Cache-Control: no-store", headers)
        self.assertNotIn(str(self.root).encode(), body)
        return json.loads(body)

    async def assert_r21_unavailable(self):
        catalogue = await self.catalogue()
        self.assertEqual(catalogue["version"], 1)
        r21 = next(model for model in catalogue["models"] if model["id"] == "next")
        self.assertFalse(r21["available"])
        self.assertIsNone(r21["manifestUrl"])
        self.assertIsNone(r21["idleMotion"])
        status, _, _ = await self.request("/models/next/Jade.model3.json")
        self.assertEqual(status, 503, "unavailable r21 must not serve another model")

    async def test_built_in_r21_is_default_with_web_manifest_and_expressions(self):
        await self.assert_r21_unavailable()
        native = bundle(self.r21)
        native["FileReferences"]["Motions"] = {"Idle": [{"File": "Idle.motion3.json"}]}
        (self.r21 / "Idle.motion3.json").write_text("{}", encoding="utf-8")
        manifest = self.r21 / "Jade_r21_v45.model3.json"
        manifest.write_text(json.dumps(native), encoding="utf-8")
        catalogue = await self.catalogue()
        self.assertEqual(catalogue["defaultId"], "next")
        next_profile = catalogue["models"][1]
        self.assertEqual(next_profile["idleMotion"], "Idle")
        status, model, _ = await self.request(next_profile["manifestUrl"])
        self.assertEqual(status, 200)
        expressions = json.loads(model)["FileReferences"]["Expressions"]
        self.assertEqual([entry["Name"] for entry in expressions],
                         ["Blink", "WinkL", "WinkR", "Surprised"])
        for entry in expressions:
            status, body, _ = await self.request("/models/next/" + entry["File"])
            self.assertEqual(status, 200)
            self.assertTrue(json.loads(body)["Parameters"])
        self.assertEqual(json.loads(manifest.read_text(encoding="utf-8")), native)
        status, _, _ = await self.request("/models/next/Jade_r21_v45.model3.json")
        self.assertEqual(status, 404)

    async def test_mobile_bundle_reuses_inventory_and_rechecks_selected_file(self):
        native = bundle(self.r21)
        manifest = self.r21 / "Jade_r21_mobile.model3.json"
        manifest.write_text(json.dumps(native), encoding="utf-8")
        route = "/models/next/"
        self.assertEqual((await self.request(route + "Jade.model3.json"))[0], 200)
        # A burst of asset fetches does not read other motions or textures.
        index = self.gateway._r21_index
        self.assertIsNotNone(index)
        texture = self.r21 / "textures/texture.png"
        texture.write_bytes(b"version https://git-lfs.github.com/spec/v1")
        self.assertEqual((await self.request(route + "Jade.moc3"))[0], 200)
        self.assertIs(self.gateway._r21_index, index)
        self.assertEqual((await self.request(route + "textures/texture.png"))[0], 503)
        self.assertEqual((await self.request(route + "Jade.model3.json"))[0], 503)
        texture.write_bytes(b"\x89PNG\r\n\x1a\nversion2")
        self.assertEqual((await self.request(route + "Jade.model3.json"))[0], 200)
        (self.r21 / "new.moc3").write_bytes(b"MOC3new")
        native["FileReferences"]["Moc"] = "new.moc3"
        manifest.write_text(json.dumps(native), encoding="utf-8")
        self.assertEqual((await self.request(route + "Jade.moc3"))[0], 404)
        self.assertEqual((await self.request(route + "new.moc3"))[1], b"MOC3new")

    async def test_catalogue_and_r21_keep_existing_owner_boundary(self):
        next_dir = self.root / "next"
        bundle(next_dir)
        self.gateway.second_model_dir = next_dir
        for path in ("/assets/avatar-models.json",
                     "/models/next/Jade.model3.json", "/models/next/Jade.moc3"):
            for owner in (None, "stranger@example.test"):
                with self.subTest(path=path, owner=owner):
                    status, _, _ = await self.request(path, owner=owner, bearer=True)
                    self.assertEqual(status, 403)
            # Static model assets retain the same Tailscale owner-only boundary.
            status, _, _ = await self.request(path)
            self.assertEqual(status, 200)

    async def test_mobile_manifest_selects_stage_assets_without_changing_native_bundle(self):
        native = bundle(self.r21)
        (self.r21 / "Jade_r21_v45.model3.json").write_text(json.dumps(native), encoding="utf-8")
        (self.r21 / "mobile").mkdir()
        (self.r21 / "mobile/Jade.moc3").write_bytes(b"MOC3mobile")
        (self.r21 / "mobile/stage.motion3.json").write_text("{}", encoding="utf-8")
        mobile = {"Version": 3, "FileReferences": {
            **native["FileReferences"],
            "Moc": "mobile/Jade.moc3",
            "Motions": {"Playful": [{"File": "mobile/stage.motion3.json"}]},
        }}
        (self.r21 / "Jade_r21_mobile.model3.json").write_text(json.dumps(mobile), encoding="utf-8")

        status, data, _ = await self.request("/models/next/Jade.model3.json")
        self.assertEqual(status, 200)
        refs = json.loads(data)["FileReferences"]
        self.assertEqual(refs["Moc"], "mobile/Jade.moc3")
        self.assertEqual(refs["Motions"], mobile["FileReferences"]["Motions"])
        status, data, _ = await self.request("/models/next/mobile/Jade.moc3")
        self.assertEqual((status, data), (200, b"MOC3mobile"))
        status, _, _ = await self.request("/models/next/Jade.moc3")
        self.assertEqual(status, 404)
        self.assertEqual(json.loads((self.r21 / "Jade_r21_v45.model3.json").read_text()), native)

    async def test_ar_model_serves_only_the_published_glb_and_supports_cellular_ranges(self):
        source = self.root / "jade.glb"
        data = b"glTF" + bytes(range(250))
        source.write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        with patch("src.jade_runtime.mobile_gateway.AR_MODEL_FILE", source), \
                patch("src.jade_runtime.mobile_gateway.AR_MODEL_SHA256", digest):
            status, _, _ = await self.request(AR_MODEL_ROUTE, owner=None)
            self.assertEqual(status, 403)
            status, body, head = await self.request(AR_MODEL_ROUTE, byte_range="bytes=24-54")
            self.assertEqual((status, body), (206, data[24:55]))
            self.assertIn(b"model/gltf-binary", head)
            self.assertIn(b"bytes 24-54/254", head)
            self.assertEqual((await self.request(AR_MODEL_ROUTE))[1], data)
            self.assertEqual((await self.request(AR_MODEL_ROUTE, byte_range="bytes=500-550"))[0], 416)
            source.write_bytes(b"version https://git-lfs.github.com/spec/v1")
            self.assertEqual((await self.request(AR_MODEL_ROUTE))[0], 503)

    async def test_public_r21_ranges_require_exact_published_bytes_and_owner(self):
        native = bundle(self.r21)
        write_manifest(self.r21, native)
        (self.r21 / "Jade_r21_mobile.model3.json").write_text(json.dumps(native), encoding="utf-8")
        moc = self.r21 / "Jade.moc3"
        data = b"MOC3" + b"x" * (1_048_576 + 50)
        moc.write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        alias = f"public-v1/{digest}/Jade.moc3"
        with patch("src.jade_runtime.mobile_gateway.R21_PUBLIC_ASSETS",
                   {"Jade.moc3": (digest, len(data))}):
            status, body, _ = await self.request("/models/next/Jade.model3.json")
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["FileReferences"]["Moc"], alias)
            self.assertEqual(json.loads(body)["FileReferences"]["Textures"], native["FileReferences"]["Textures"])
            url = "/models/next/" + alias
            status, body, headers = await self.request(url, byte_range="bytes=0-1048575")
            self.assertEqual((status, body), (206, data[:1048576]))
            self.assertIn(f"Content-Range: bytes 0-1048575/{len(data)}".encode(), headers)
            self.assertIn(b"Cache-Control: no-store", headers)
            status, body, _ = await self.request(url, byte_range="bytes=1048576-2097151")
            self.assertEqual((status, body), (206, data[1048576:]))
            status, body, _ = await self.request(url)
            self.assertEqual((status, body), (200, data))
            for invalid in ("bytes=0-1048576", "bytes=-500", "bytes=0-4,9-20", "bytes=9999999-9999999"):
                status, _, _ = await self.request(url, byte_range=invalid)
                self.assertEqual(status, 416)
            status, _, _ = await self.request(url, byte_range="bytes=0-4", owner="stranger@example.test")
            self.assertEqual(status, 403)

            # A same-size local modification cannot use the published alias.
            moc.write_bytes(data[:-1] + b"y")
            status, body, _ = await self.request("/models/next/Jade.model3.json")
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["FileReferences"]["Moc"], "Jade.moc3")
            status, _, _ = await self.request(url)
            self.assertEqual(status, 404)
            moc.write_bytes(data)
            self.gateway.second_model_dir = self.r21
            status, body, _ = await self.request("/models/next/Jade.model3.json")
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["FileReferences"]["Moc"], "Jade.moc3")
            status, _, _ = await self.request(url)
            self.assertEqual(status, 404)
            status, body, _ = await self.request("/models/next/Jade.moc3", byte_range="bytes=0-4")
            self.assertEqual((status, body), (200, data))

    async def test_missing_or_partial_bundle_makes_r21_unavailable(self):
        self.gateway.second_model_dir = self.root / "missing"
        await self.assert_r21_unavailable()
        next_dir = self.root / "partial"
        next_dir.mkdir()
        self.gateway.second_model_dir = next_dir
        await self.assert_r21_unavailable()
        write_manifest(next_dir, {"Version": 3, "FileReferences": {
            "Moc": "Jade.moc3", "Textures": ["texture.png"]}})
        await self.assert_r21_unavailable()
        status, _, _ = await self.request("/models/next/Jade.model3.json")
        self.assertEqual(status, 503)

    async def test_valid_bundle_serves_only_declared_r21_assets(self):
        next_dir = self.root / "next"
        original = bundle(next_dir)
        self.gateway.second_model_dir = next_dir
        (next_dir / "Jade_idle.motion3.json").write_text("{}", encoding="utf-8")
        (next_dir / "private.txt").write_text("private", encoding="utf-8")
        catalogue = await self.catalogue()
        self.assertEqual(catalogue["defaultId"], "next")
        second = catalogue["models"][1]
        self.assertTrue(second["available"])
        self.assertEqual(second["manifestUrl"], "/models/next/Jade.model3.json")
        self.assertEqual(second["presentation"], "full")
        self.assertFalse(second["classicIntents"])
        self.assertIsNone(second["idleMotion"])
        status, model, _ = await self.request(second["manifestUrl"])
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(model), original)
        status, data, _ = await self.request("/models/next/Jade.moc3")
        self.assertEqual((status, data), (200, b"MOC3next"))
        for name in ("private.txt", "Jade_idle.motion3.json", "../outside/Jade.moc3"):
            status, _, _ = await self.request("/models/next/" + name)
            self.assertEqual(status, 404)
        status, _, _ = await self.request("/models/unknown/Jade.model3.json")
        self.assertEqual(status, 404)
        status, _, _ = await self.request("/models/next/%2e%2e/outside/Jade.moc3")
        self.assertEqual(status, 400)

    async def test_referenced_optional_assets_are_whitelisted_only_in_their_bundle(self):
        next_dir = self.root / "next"
        original = bundle(next_dir)
        original["FileReferences"].update({
            "Physics": "physics.json", "Expressions": [{"Name": "Smile", "File": "smile.exp3.json"}],
            "Motions": {"Wave": [{"File": "wave.motion3.json"}]}})
        for name in ("physics.json", "smile.exp3.json", "wave.motion3.json"):
            (next_dir / name).write_text("{}", encoding="utf-8")
        write_manifest(next_dir, original)
        self.gateway.second_model_dir = next_dir
        self.assertTrue((await self.catalogue())["models"][1]["available"])
        for name in ("physics.json", "smile.exp3.json", "wave.motion3.json"):
            status, data, _ = await self.request("/models/next/" + name)
            self.assertEqual((status, data), (200, b"{}"))
            status, _, _ = await self.request("/models/unknown/" + name)
            self.assertEqual(status, 404)

    async def test_invalid_references_do_not_escape_the_slot(self):
        next_dir = self.root / "next"
        original = bundle(next_dir)
        self.gateway.second_model_dir = next_dir
        for invalid in ("../outside/Jade.moc3", "/Jade.moc3", "https://example.test/Jade.moc3",
                        "textures/../Jade.moc3", "textures//Jade.moc3", "private.txt", 42):
            with self.subTest(reference=invalid):
                model = json.loads(json.dumps(original))
                model["FileReferences"]["Moc"] = invalid
                write_manifest(next_dir, model)
                await self.assert_r21_unavailable()
                status, _, _ = await self.request("/models/next/Jade.model3.json")
                self.assertEqual(status, 503)

    async def test_lfs_placeholders_empty_files_and_malformed_json_are_unavailable(self):
        next_dir = self.root / "next"
        original = bundle(next_dir)
        self.gateway.second_model_dir = next_dir
        for data in (b"", b"not a moc3", b"version https://git-lfs.github.com/spec/v1\noid sha256:fixture\n"):
            with self.subTest(asset=data[:7]):
                (next_dir / "Jade.moc3").write_bytes(data)
                await self.assert_r21_unavailable()
        (next_dir / "Jade.moc3").write_bytes(b"MOC3next")
        texture = next_dir / "textures/texture.png"
        original_texture = texture.read_bytes()
        texture.write_bytes(b"not a PNG")
        await self.assert_r21_unavailable()
        texture.write_bytes(original_texture)
        for model in ({}, {"Version": 3, "FileReferences": []},
                      {"Version": 3, "FileReferences": {"Moc": "Jade.moc3", "Textures": []}},
                      {"Version": 3, "FileReferences": {
                          "Moc": "Jade.moc3", "Textures": ["textures/texture.png"] * 65}},
                      {"Version": 3, "FileReferences": {**original["FileReferences"], "Motions": []}}):
            with self.subTest(model=model):
                write_manifest(next_dir, model)
                await self.assert_r21_unavailable()
        (next_dir / "Jade.model3.json").write_text("not JSON", encoding="utf-8")
        await self.assert_r21_unavailable()

    async def test_symlink_manifest_directory_and_asset_are_unavailable(self):
        next_dir = self.root / "next"
        bundle(next_dir)
        self.gateway.second_model_dir = next_dir
        original_manifest = next_dir / "Jade.model3.json"
        outside_manifest = self.root / "manifest.json"
        original_manifest.replace(outside_manifest)
        try:
            original_manifest.symlink_to(outside_manifest)
        except OSError:
            self.skipTest("symlink creation is unavailable on this platform")
        await self.assert_r21_unavailable()
        original_manifest.unlink()
        outside_manifest.replace(original_manifest)
        texture = next_dir / "textures/texture.png"
        outside_texture = self.root / "texture.png"
        texture.replace(outside_texture)
        texture.symlink_to(outside_texture)
        await self.assert_r21_unavailable()
        texture.unlink()
        outside_texture.replace(texture)
        texture_dir = next_dir / "textures"
        real_textures = next_dir / "real-textures"
        texture_dir.rename(real_textures)
        texture_dir.symlink_to(real_textures, target_is_directory=True)
        await self.assert_r21_unavailable()
        texture_dir.unlink()
        real_textures.rename(texture_dir)
        alias = self.root / "linked-next"
        alias.symlink_to(next_dir, target_is_directory=True)
        self.gateway.second_model_dir = alias
        await self.assert_r21_unavailable()

    async def test_bundle_disappearing_after_catalogue_makes_r21_unavailable(self):
        next_dir = self.root / "next"
        bundle(next_dir)
        self.gateway.second_model_dir = next_dir
        self.assertTrue((await self.catalogue())["models"][1]["available"])
        (next_dir / "textures/texture.png").unlink()
        status, _, _ = await self.request("/models/next/Jade.model3.json")
        self.assertEqual(status, 503)
        await self.assert_r21_unavailable()


if __name__ == "__main__":
    unittest.main()
