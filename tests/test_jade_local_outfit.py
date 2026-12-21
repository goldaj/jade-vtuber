"""An ephemeral material on a synthetic owner gateway. No installed model required."""
import asyncio
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

from src.jade_runtime.avatar_r21 import R21_MANIFEST
from src.jade_runtime.mobile_gateway import MobileGateway, PRESENTATION_ROUTE
from src.jade_runtime.mobile_local_outfit import CONFIG, EDGE, LocalOutfit, ROUTE, enroll


def solid(side, value):
    def chunk(name, body):
        return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))
    header = struct.pack(">IIBBBBB", side, side, 8, 6, 0, 0, 0)
    data = zlib.compress((b"\0" + bytes([value, value, value, 255]) * side) * side, 1)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", data) + chunk(b"IEND", b"")


class OfflinePackage:
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.public = home / "public"
        self.art = home / "art"
        self.package = self.art / "Jade_local"
        self.profile = home / "profile"
        self.page = self.package / "page4.png"
        self.source = self.art / "jade_local.png"
        self.material = solid(EDGE, 90)
        refs = {"Moc": "rig.moc3", "Textures": [f"page{i}.png" for i in range(5)],
                "Motions": {"Idle": [{"File": "idle.json"}]}}
        for folder in (self.public, self.package):
            folder.mkdir(parents=True)
            (folder / R21_MANIFEST).write_text(json.dumps({"Version": 3, "FileReferences": refs}))
            (folder / refs["Moc"]).write_bytes(b"MOC3fixture")
            (folder / "idle.json").write_text("{}")
            for name in refs["Textures"]:
                (folder / name).write_bytes(solid(1, 12))
        self.source.write_bytes(solid(2, 60))
        self.page.write_bytes(self.material)
        self.offer = enroll(self.profile, self.art, public=self.public)
        self.slot = LocalOutfit(self.profile, public=self.public)


class PackageTests(OfflinePackage, unittest.TestCase):
    def test_description_belongs_to_the_registered_drawing_and_does_not_replace_it(self):
        first = self.source.read_bytes()
        profile = (self.profile / CONFIG).read_bytes()
        card = {"outfit": "Premier essai", "top": "Haut A", "bottom": "Bas A"}
        self.assertIsNone(self.slot.describe())
        self.slot.describe(save=card)
        with self.assertRaises(ValueError):
            self.slot.describe(save={"top": "Incomplet"})
        self.assertEqual(self.slot.describe(), card)
        self.assertEqual((self.profile / CONFIG).read_bytes(), profile)
        self.assertEqual(self.source.read_bytes(), first)
        self.assertEqual(self.slot.current(download=True), self.material)
        self.source.write_bytes(solid(2, 45))
        enroll(self.profile, self.art, public=self.public, replace=True)
        self.assertIsNone(self.slot.describe())
        self.slot.describe(save={**card, "outfit": "Deuxième essai"})
        self.source.write_bytes(first)
        enroll(self.profile, self.art, public=self.public, replace=True)
        self.assertEqual(self.slot.describe(), card)

    def test_complete_model_this_pc_and_source_required_after_a_cache_hit(self):
        self.assertEqual(self.slot.current(), self.offer)
        self.assertEqual(self.slot.current(download=True), self.material)
        self.assertEqual(set(self.offer), {"bytes", "moc", "sha256"})
        for file in (self.source, self.page, self.package / R21_MANIFEST, self.package / "rig.moc3",
                     self.package / "idle.json", self.package / "page2.png", self.profile / CONFIG):
            with self.subTest(file=file.name):
                saved = file.rename(file.with_suffix(".missing"))
                self.assertIsNone(self.slot.current())
                self.assertIsNone(self.slot.current(download=True))
                saved.rename(file)
                self.assertEqual(self.slot.current(), self.offer)
        with patch("src.jade_runtime.mobile_local_outfit.socket.gethostname", return_value="other-host"):
            self.assertIsNone(self.slot.current())
        self.assertEqual(self.slot.current(), self.offer)

    def test_invalid_replacement_never_served_or_automatically_enrolled(self):
        self.assertEqual(self.slot.current(), self.offer)
        before = (self.profile / CONFIG).read_bytes()
        for bad in (solid(16, 1), self.material[:-5], self.material + b"bad", b"not a png"):
            self.page.write_bytes(bad)
            with self.assertRaises(ValueError):
                enroll(self.profile, self.art, public=self.public, replace=True)
            self.assertEqual((self.profile / CONFIG).read_bytes(), before)
            self.assertIsNone(self.slot.current())
        self.page.write_bytes(solid(EDGE, 10))
        self.assertIsNone(self.slot.current())
        with self.assertRaises(FileExistsError):
            enroll(self.profile, self.art, public=self.public)
        renewed = enroll(self.profile, self.art, public=self.public, replace=True)
        self.assertNotEqual(renewed["sha256"], self.offer["sha256"])
        self.assertEqual(self.slot.current(), renewed)
        self.source.write_bytes(solid(2, 61))
        self.assertIsNone(self.slot.current(download=True))
        (self.package / "rig.moc3").write_bytes(b"MOC3other")
        with self.assertRaises(ValueError):
            enroll(self.profile, self.art, public=self.public, replace=True)
        (self.profile / CONFIG).write_bytes(b"{broken")
        self.assertIsNone(self.slot.current())


class RouteTests(OfflinePackage, unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.key = "x" * 40
        actions = SimpleNamespace(hairstyle=SimpleNamespace(current=lambda: {}),
                                  room=SimpleNamespace(current=lambda: {"room": "bedroom"}))
        with patch("src.jade_runtime.mobile_gateway.R21_MODEL", self.public):
            self.app = MobileGateway(SimpleNamespace(runtime_actions=actions), None,
                                     token=self.key, owner_login="test@example.invalid",
                                     public_origin="https://test.ts.net", device_dir=self.profile)
        self.server = await asyncio.start_server(self.app._accept, "127.0.0.1", port=0)

    async def asyncTearDown(self):
        self.server.close()
        await self.server.wait_closed()
        if self.app.connections:
            await asyncio.gather(*self.app.connections, return_exceptions=True)

    async def request(self, route, *, owner=True, auth=True, origin="https://test.ts.net"):
        reader, writer = await asyncio.open_connection("127.0.0.1", self.server.sockets[0].getsockname()[1])
        fields = [f"GET {route} HTTP/1.1", "Host: localhost", f"Origin: {origin}"]
        if owner:
            fields.append("Tailscale-User-Login: test@example.invalid")
        if auth:
            fields.append("Authorization: Bearer " + self.key)
        writer.write(("\r\n".join(fields) + "\r\n\r\n").encode())
        await writer.drain()
        header, body = (await reader.read()).split(b"\r\n\r\n", 1)
        writer.close()
        await writer.wait_closed()
        return int(header.split()[1]), header, body

    async def test_authenticated_memory_only_and_rechecked_during_selection(self):
        for route in (PRESENTATION_ROUTE, ROUTE):
            self.assertEqual((await self.request(route, owner=False))[0], 403)
            self.assertEqual((await self.request(route, auth=False))[0], 401)
            self.assertEqual((await self.request(route, origin="https://another.invalid"))[0], 403)
        status, _, info = await self.request(PRESENTATION_ROUTE)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(info)["localOutfit"], self.offer)
        self.assertNotIn(b"jade_local", info)
        status, header, page = await self.request(ROUTE)
        self.assertEqual(status, 200)
        self.assertEqual(page, self.material)
        self.assertIn(b"Cache-Control: no-store", header)
        self.assertIn(b"Content-Type: image/png", header)
        self.assertNotIn(str(self.art).encode(), header)
        self.assertNotEqual((await self.request("/models/next/jade_local.png"))[0], 200)
        self.source.unlink()
        self.assertEqual((await self.request(ROUTE))[0], 404)
        self.assertNotIn("localOutfit", json.loads((await self.request(PRESENTATION_ROUTE))[2]))

    async def test_no_implicit_slot_for_unpaired_or_custom_rig(self):
        self.assertIsNone(MobileGateway(None, None, token=self.key, device_dir=self.profile).local_outfit)
        self.assertIsNone(MobileGateway(None, None, token=self.key, device_dir=self.profile,
                                        owner_login="test@example.invalid", public_origin="https://test.ts.net",
                                        second_model_dir=self.public).local_outfit)
