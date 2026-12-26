"""Offline tests of the owner-only PWA, no OpenAI/Tailscale/live microphone."""
import asyncio
import base64
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import wave

from src.jade_runtime.config import Settings
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.mobile_gateway import (
    MAX_WAV, MobileGateway, WEB_FILES, WEB_ROOT, validate_wav)
from src.jade_runtime.orchestrator import Runtime
from src.jade_runtime.output_router import OutputRouter
from src.jade_runtime.runtime_actions import RuntimeActions
from src.jade_runtime.turn_logging import planned_destinations


def wav16(frames=1600):
    output = BytesIO()
    with wave.open(output, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(16000)
        stream.writeframes(b"\0\0" * frames)
    return output.getvalue()


class FakeOpenAI:
    def __init__(self):
        self.prompts = []
        self.transcripts = []
        self.speeches = []
        self.settings = SimpleNamespace(tts_pitch_semitones=0.0)

    async def complete(self, messages):
        self.prompts.append(messages)
        return "[INTENT:tender] Bonjour papa, je t'écoute."

    async def transcribe_wav(self, audio):
        self.transcripts.append(audio)
        return "Tu m'entends, Jade ?"

    async def synthesize_speech(self, text, *, intent="neutral"):
        self.speeches.append((text, intent))
        return SimpleNamespace(audio=wav16(), transcript=text)


class MobileBackendTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.fake = FakeOpenAI()
        self.reply_log = []
        self.mobile = None

        async def on_reply(reply):
            self.reply_log.append(reply)
            self.mobile.deliver(reply)

        self.runtime = Runtime(
            Dialogue(self.fake, "Tu es Jade.", random_reply_rate=0),
            on_reply,
        )
        await self.runtime.start()
        self.mobile = MobileGateway(self.runtime, self.fake,
                                    token="x" * 40,
                                    port=8766)
        self.server = await asyncio.start_server(
            self.mobile._accept, "127.0.0.1", port=0)
        self.port = self.server.sockets[0].getsockname()[1]

    async def asyncTearDown(self):
        self.server.close()
        await self.server.wait_closed()
        if self.mobile.connections:
            await asyncio.gather(*self.mobile.connections, return_exceptions=True)
        await self.runtime.stop(graceful=False)

    async def request(self, method, route, *, body=b"", headers=None):
        reader, writer = await asyncio.open_connection("127.0.0.1", self.port)
        extra = headers or {}
        lines = [f"{method} {route} HTTP/1.1", f"Host: 127.0.0.1:{self.port}"]
        if method == "POST" and "Content-Length" not in extra:
            lines.append(f"Content-Length: {len(body)}")
        lines.extend(f"{key}: {value}" for key, value in extra.items())
        packet = ("\r\n".join(lines) + "\r\n\r\n").encode() + body
        writer.write(packet)
        await writer.drain()
        raw = await asyncio.wait_for(reader.read(), timeout=4)
        writer.close()
        await writer.wait_closed()
        status = int(raw.split(b"\r\n", 1)[0].split()[1])
        payload = raw.split(b"\r\n\r\n", 1)[1]
        return status, payload, raw

    def headers(self, content_type):
        return {"Authorization": "Bearer " + "x" * 40,
                "Content-Type": content_type}

    async def test_android_tailnet_phone_only_without_browser_login(self):
        from unittest.mock import patch
        from src.jade_runtime.mobile_access import MobileAccess, TICKET_TTL, authorized
        from tools.jade_android_pair import addresses

        root = self.mobile.companion_dir = Path(self.temp.name)
        origin = self.mobile.public_origin = "https://jade.example.ts.net"
        owner = self.mobile.owner_login = "owner"
        device = self.mobile.devices = MobileAccess(root, self.mobile.token, owner, origin)
        peer = {"UserID": 3, "OS": "android", "TailscaleIPs": ["100.64.0.2"]}
        status = {"Self": {"UserID": 3}, "Peer": {"a": peer}}
        config = root / "android-peer.json"
        headers = {"Tailscale-User-Login": owner, "Origin": origin, "Content-Type": "application/json",
                   "X-Forwarded-Proto": "https", "X-Forwarded-For": "100.64.0.2", "X-Jade-Android": "2"}
        async def open_phone(**changes):
            return await self.request("POST", "/api/android/session", headers={**headers, **changes}, body=b"{}")

        self.assertEqual((await open_phone())[0], 403)
        config.write_text(json.dumps({"grant": "a" * 32, "addresses": addresses(status)}))
        status["Peer"]["b"] = peer
        self.assertRaises(ValueError, addresses, status)
        for key, value in [("X-Forwarded-For", "100.64.0.3"), ("Tailscale-User-Login", "someone"),
                           ("X-Forwarded-For", "100.64.0.2, 100.64.0.3"), ("Sec-Fetch-Mode", "cors"),
                           ("Origin", "https://other.invalid"), ("X-Jade-Android", "")]:
            self.assertEqual((await open_phone(**{key: value}))[0], 403)
        code, result, _ = await open_phone()
        self.assertEqual(code, 200)
        ticket = json.loads(result)["ticket"]
        self.assertNotEqual(ticket, self.mobile.token)
        self.assertFalse(authorized(self.mobile.token, device, ticket + "a"))
        self.assertTrue(authorized(self.mobile.token, device, ticket))
        auth = {**headers, "Authorization": "Bearer " + ticket}
        self.assertEqual((await self.request("GET", "/api/android/info", headers=auth))[0], 200)
        self.assertEqual((await self.request("POST", "/api/auth", headers=auth, body=b"{}"))[0], 200)
        self.assertEqual((await self.request("POST", "/api/auth", headers=headers, body=b"{}"))[0], 401)
        with patch("src.jade_runtime.mobile_access.time.time", return_value=int(ticket.split(".")[1]) + TICKET_TTL):
            self.assertFalse(device.accepts(ticket))
        config.unlink()
        self.assertFalse(authorized(self.mobile.token, device, ticket))

    async def test_paired_phone_download_without_login_and_resume(self):
        import hashlib
        from src.jade_runtime.mobile_access import MobileAccess

        root = self.mobile.companion_dir = Path(self.temp.name)
        origin = self.mobile.public_origin = "https://jade.example.ts.net"
        owner = self.mobile.owner_login = "owner"
        self.mobile.devices = MobileAccess(root, self.mobile.token, owner, origin)
        (root / "android-peer.json").write_text(json.dumps({"grant": "b" * 32, "addresses": ["100.64.0.2"]}))
        folder = root / "android"
        folder.mkdir()
        content = b"demo android file" * 10000
        digest = hashlib.sha256(content).hexdigest()
        (folder / f"Jade-{digest}.apk").write_bytes(content)
        (folder / "jade-android.json").write_text(json.dumps({
            "version": "2.0.0", "sha256": digest, "certificate": "c" * 64, "size": len(content)}))
        link = "/android/Jade.apk"
        headers = {"Tailscale-User-Login": owner, "X-Forwarded-Proto": "https",
                   "X-Forwarded-For": "100.64.0.2", "Sec-Fetch-Mode": "navigate"}
        self.assertEqual((await self.request("GET", link, headers={**headers, "X-Forwarded-For": "100.64.0.3"}))[0], 403)
        status, data, raw = await self.request("HEAD", link, headers=headers)
        self.assertEqual((status, data), (200, b""))
        self.assertIn(f"Content-Length: {len(content)}".encode(), raw)
        self.assertIn(f'ETag: "{digest}"'.encode(), raw)
        for part, expected in [("1024-", content[1024:]), ("0-16383", content[:16384]), ("-512", content[-512:])]:
            result = await self.request("GET", link, headers={**headers, "Range": "bytes=" + part})
            self.assertEqual(result[:2], (206, expected))
        self.assertEqual((await self.request("GET", link, headers={**headers, "Range": "bytes=900000-"}))[0], 416)
        fresh = await self.request("GET", link, headers={**headers, "Range": "bytes=8-", "If-Range": '"old"'})
        self.assertEqual(fresh[:2], (200, content))

    async def test_android_distribution_is_private_and_bound_to_the_announced_build(self):
        import hashlib
        root = self.mobile.companion_dir = Path(self.temp.name)
        folder = root / "android"
        folder.mkdir()
        content = b"demo android file"
        digest = hashlib.sha256(content).hexdigest()
        package = folder / f"Jade-{digest}.apk"
        package.write_bytes(content)
        route = f"/api/android/{digest}.apk"
        headers = self.headers("application/json")
        meta = folder / "jade-android.json"
        record = {"version": "0.1.0", "sha256": digest, "certificate": "c" * 64, "size": len(content)}
        meta.write_text(json.dumps(record))
        status, page, _ = await self.request("GET", "/assets/salon.html", headers=headers)
        self.assertEqual(status, 200)
        self.assertIn(f'data-companion="{digest}" data-version="0.1.0"'.encode(), page)
        self.assertNotIn(digest.encode(), (await self.request("GET", "/"))[1])
        self.assertEqual((await self.request("GET", route))[0], 401)
        status, data, raw = await self.request("GET", route, headers=headers)
        self.assertEqual((status, data), (200, content))
        self.assertIn(b"application/vnd.android.package-archive", raw)
        self.assertIn(b"Jade-0.1.0.apk", raw)
        package.write_bytes(b"X" * len(content))
        self.assertEqual((await self.request("GET", route, headers=headers))[0], 404)
        package.write_bytes(content)
        meta.write_text(json.dumps({**record, "version": "broken"}))
        self.assertEqual((await self.request("GET", route, headers=headers))[0], 404)

    async def test_device_signin_requires_private_origin_and_covers_salon_live_and_revocation(self):
        from unittest.mock import patch
        from src.jade_runtime.mobile_access import MobileAccess, otp, valid_ticket

        self.mobile.owner_login = "owner"
        origin = self.mobile.public_origin = "https://jade.example.ts.net"
        devices = self.mobile.devices = MobileAccess(self.temp.name, self.mobile.token, "owner", origin)
        headers = {"Tailscale-User-Login":"owner", "Content-Type":"application/json", "Origin":origin}
        now = 1714143000
        salt, _, recovery = devices.prepare()
        step = now // 30
        with patch("src.jade_runtime.mobile_access.time.time", return_value=now - 30):
            self.assertTrue(devices.enroll(salt, recovery, otp(devices.seed(salt), step - 1)))
        with patch("src.jade_runtime.mobile_access.time.time", return_value=now):
            route = "/api/auth/device"
            body = json.dumps({"action": "unlock", "code": otp(devices.seed(salt), step),
                               "remember": True}).encode()
            self.assertIn(b'data-auth-device="on"', (await self.request("GET", "/", headers=headers))[1])
            for bad in ({"Origin":""}, {"Origin":"https://other.example.ts.net"},
                        {"Tailscale-User-Login":"other"}):
                result = await self.request("POST", route, headers={**headers, **bad}, body=body)
                self.assertEqual(result[0], 403)
            status, data, raw = await self.request("POST", route, headers=headers, body=body)
            self.assertEqual(status, 200)
            self.assertIn(b"Set-Cookie: __Host-JadeDevice=", raw)
            access = json.loads(data)["access"]
            self.assertNotEqual(access, self.mobile.token)
            self.assertTrue(await valid_ticket(self.mobile, access))
            approved = {**headers, "Authorization": "Bearer " + access}
            for path in ("/assets/salon.html", "/api/live/capabilities"):
                self.assertEqual((await self.request("GET", path, headers=approved))[0], 200)
            self.assertEqual((await self.request("POST", "/api/auth", headers=approved, body=b"{}"))[0], 200)
            devices.revoke()
            self.assertFalse(await valid_ticket(self.mobile, access))
            self.assertEqual((await self.request("GET", "/assets/salon.html", headers=approved))[0], 401)
            self.assertTrue(await valid_ticket(self.mobile, self.mobile.token))

    async def test_context_dashboard_is_authenticated_and_follows_real_dialogue(self):
        route = "/api/context"
        headers = self.headers("application/json")
        status, _, _ = await self.request("POST", route, body=b"{}")
        self.assertEqual(status, 401)
        status, payload, _ = await self.request("POST", route, body=b"{}", headers=headers)
        self.assertEqual(status, 200)
        self.assertIsNone(json.loads(payload)["turn"])
        await self.runtime.dialogue.respond(Incoming("mobile", "Goldaj", "Jade, phrase témoin"))
        status, payload, _ = await self.request("POST", route, body=b"{}", headers=headers)
        turn = json.loads(payload)["turn"]
        self.assertEqual((status, turn["source"], turn["mode"]), (200, "mobile", "text"))
        self.assertGreater(turn["parts"]["user"]["kept"], 0)
        self.assertNotIn("phrase témoin", str(turn))
        invalid = json.dumps({"key": turn["key"], "ref": "1234567890", "feedback": True}).encode()
        status, _, _ = await self.request("POST", route, body=invalid, headers=headers)
        self.assertEqual(status, 400)

    async def test_runner_probe_closes_without_an_http_response(self):
        reader, writer = await asyncio.open_connection("127.0.0.1", self.port)
        try:
            writer.write_eof()
            self.assertEqual(await asyncio.wait_for(reader.read(), timeout=3), b"")
        finally:
            writer.close()
            await writer.wait_closed()

    async def test_hyperliquid_answer_reaches_mobile_text_and_requested_voice(self):
        trading = {"assets": {"BTC": {"position": {"unrealized_pnl_usd": "47193.20"}}}}
        report = SimpleNamespace(observation_age="12 min", for_asset=lambda *args, **kwargs: trading)
        expected = "Le PnL latent de BTC est de 47 193,20 USDC. Le relevé date de 12 min."
        request = json.dumps({
            "operation": "trading_status", "target": "", "value": "", "offset": 0,
        })
        results = []

        class FakeTradingChat(FakeOpenAI):
            async def complete_with_tools(self, messages, actions):
                self.prompts.append(messages)
                result = await actions.runtime_action(request)
                results.append(result)
                if result["trading"] == trading and result["observation_age"] == "12 min":
                    return "[INTENT:neutral] " + expected
                raise AssertionError("position and observation age not available to the model")

        backend = FakeTradingChat()
        self.runtime.dialogue.backend = backend
        reader = SimpleNamespace(read=AsyncMock(return_value=report))
        self.runtime.runtime_actions = RuntimeActions(trading_reader=reader)
        self.runtime.delivery_plan = lambda reply: OutputRouter.plan(reply, mobile=True)
        body = json.dumps({"session": "trading-test", "text": "État du bot ?", "speak": True}).encode()

        code, _, _ = await self.request("POST", "/api/chat", body=body)
        self.assertEqual(code, 401)
        reader.read.assert_not_awaited()

        code, payload, _ = await self.request("POST", "/api/chat", body=body,
                                              headers=self.headers("application/json"))
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(payload)["reply"], expected)
        self.assertEqual(self.fake.speeches, [(expected, "neutral")])
        self.assertEqual(results[0]["status"], "ok")
        reader.read.assert_awaited_once()

    async def test_report_panel_reuses_local_actions_without_an_audio_or_text_turn(self):
        from src.jade_runtime.local_reports import LocalReports
        from src.jade_runtime.memory_store import MemoryStore
        from src.jade_runtime.runtime_actions import RuntimeActions

        store = MemoryStore(Path(self.temp.name).resolve() / "bilan.sqlite3")
        store.enable(("microphone", "goldaj"))
        actions = self.runtime.runtime_actions = RuntimeActions(store)
        actions.reports = LocalReports(self.runtime, actions)
        self.addAsyncCleanup(actions.reports.close)

        async def send(action, target):
            status, body, _ = await self.request("POST", "/api/reports",
                body=json.dumps({"action": action, "target": target, "ref": "a" * 32}).encode(),
                headers=self.headers("application/json"))
            self.assertEqual(status, 200)
            return json.loads(body)

        response = await send("launch", "diagnostic")
        identifier = response.get("id") or response["mission"]["id"]
        task = actions.reports._jobs.get(identifier)
        if task:
            await asyncio.wait_for(task, 5)
        detail = await send("read", identifier)
        self.assertEqual(detail["mission"]["state"], "succeeded", detail)
        self.assertEqual(len(detail["checkpoints"]), 3)
        await send("launch", "diagnostic")
        self.assertEqual([x["id"] for x in (await send("read", ""))["reports"]], [identifier])
        self.assertFalse(self.fake.prompts)
        self.assertFalse(self.reply_log)

    async def test_native_image_reading_never_forwards_to_chat_or_interrupts_live(self):
        import struct
        import zlib
        from src.jade_runtime.local_image import WindowsImageReader
        from src.jade_runtime.perception import PrivatePerception
        def chunk(name, data):
            return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
               + chunk(b"tEXt", b"Author\x00metadata")
               + chunk(b"IDAT", zlib.compress(b"\x00\x01\x02\x03")) + chunk(b"IEND", b""))
        payload = json.dumps({"session": "local-test", "question": "Lis ça.",
                              "png_b64": base64.b64encode(png).decode()}).encode()
        reader = WindowsImageReader(Path("synthetic"))
        self.mobile.vision = PrivatePerception(reader)
        headers = self.headers("application/json")
        status, page, _ = await self.request("GET", "/assets/salon.html", headers=headers)
        self.assertIn(b'data-image-reader="on"', page)
        previous = self.mobile.live_manager
        manager = self.mobile.live_manager = SimpleNamespace(stop_owner=AsyncMock())
        try:
            with patch.object(reader, "_read", return_value="Texte lu sur le PC") as inspect:
                status, content, _ = await self.request("POST", "/api/perception/image", body=payload, headers=headers)
                self.assertEqual(status, 200)
                self.assertEqual(json.loads(content)["observation"], "Texte lu sur le PC")
                inspect.assert_called_once()
                self.assertNotIn(b"metadata", inspect.call_args.args[0])
                manager.stop_owner.assert_not_awaited()
        finally:
            self.mobile.live_manager = previous
        self.assertEqual(self.fake.prompts, [])
        self.assertEqual(self.reply_log, [])
        self.assertEqual(self.mobile._classic_sessions, set())
        self.assertEqual(self.runtime.metrics.summary()[0]["modality"], "image")

    async def test_reader_describes_missing_text_and_colours_without_object_guesses(self):
        from src.jade_runtime.local_image import _describe, _colour
        self.assertEqual([_colour(x) for x in (0xff0000, 0x22bb44, 0x0000ff, 0xffffff, 0)],
                         ["rouge", "vert", "bleu", "blanc", "noir"])
        sample = dict(available=True, samples=[0x136034]*180 + [0xffff18]*36, lines=[])
        description = _describe(sample, (820, 1200))
        self.assertIn("portrait", description)
        self.assertIn("vert, jaune", description)
        self.assertIn("pas pu lire", description)
        sample["available"] = False
        self.assertIn("indisponible", _describe(sample, (1200, 820)))
        sample.update(available=True, lines=["    Rendez-vous   jeudi", "é"*4000])
        description = _describe(sample, (1200, 820))
        self.assertIn("Rendez-vous jeudi", description)
        self.assertLess(len(description), 4000)
        self.assertIn("limité", description)

    async def test_paused_perception_rejects_before_body_or_adapter(self):
        from src.jade_runtime.perception import PRIVATE_VISION_ENABLED
        self.assertIs(PRIVATE_VISION_ENABLED, False)
        self.mobile.vision = SimpleNamespace(describe=AsyncMock())
        route = "/api/perception/image"
        # Deliberately send headers only. A paused endpoint must not wait
        # for the declared body, even when a vision adapter was injected.
        headers = {**self.headers("application/json"), "Content-Length": "100"}
        with patch("src.jade_runtime.mobile_gateway.private_image",
                   side_effect=AssertionError("image parser must remain disabled")) as parser:
            status, payload, _ = await self.request("POST", route, headers=headers)
            self.assertEqual(status, 409)
            self.assertEqual(json.loads(payload), {"error": "perception_paused"})
            parser.assert_not_called()
        self.mobile.vision.describe.assert_not_awaited()
        self.assertEqual(self.fake.prompts, [])
        self.assertEqual(self.reply_log, [])
        self.assertEqual(self.runtime.metrics.summary(), [])
        self.assertEqual(self.mobile._classic_sessions, set())
        status, _, _ = await self.request("POST", route, headers={"Content-Length": "100"})
        self.assertEqual(status, 401)
        status, page, _ = await self.request("GET", "/assets/salon.html",
            headers=self.headers("application/json"))
        self.assertEqual(status, 200)
        before, inactive = page.split(b'<template id="vision-controls-paused">', 1)
        controls, after = inactive.split(b"</template>", 1)
        for marker in (b'id="vision-pick"', b'id="vision-file"'):
            self.assertIn(marker, controls)
            self.assertNotIn(marker, before + after)
        # Ordinary mobile dialogue remains available.
        body = json.dumps({"session": "ordinary-test", "text": "Bonjour", "speak": False}).encode()
        status, _, _ = await self.request("POST", "/api/chat", body=body,
                                          headers=self.headers("application/json"))
        self.assertEqual(status, 200)

    @patch("src.jade_runtime.perception.PRIVATE_VISION_ENABLED", True)
    async def test_private_image_requires_local_adapter_and_authorization(self):
        import struct
        import zlib
        from src.jade_runtime.perception import PrivatePerception, private_png
        def chunk(name, data):
            return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
        png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
               + chunk(b"tEXt", b"Author\x00private metadata")
               + chunk(b"IDAT", zlib.compress(b"\x00\x01\x02\x03")) + chunk(b"IEND", b""))
        encoded = base64.b64encode(png).decode()
        body = json.dumps({"session": "image-session", "question": "Que vois-tu ?", "png_b64": encoded}).encode()
        route = "/api/perception/image"
        status, _, _ = await self.request("POST", route, body=body, headers=self.headers("application/json"))
        self.assertEqual(status, 409)
        vision = SimpleNamespace(local_only=True, describe_png=AsyncMock(return_value="Un pixel."))
        self.mobile.vision = PrivatePerception(vision)
        status, _, _ = await self.request("POST", route, body=body, headers={"Content-Type": "application/json"})
        self.assertEqual(status, 401)
        vision.describe_png.assert_not_awaited()
        status, payload, _ = await self.request("POST", route, body=body, headers=self.headers("application/json"))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(payload), {"observation": "Un pixel.", "source": "local_vision"})
        sanitized = private_png(encoded)
        self.assertNotIn(b"private metadata", sanitized)
        vision.describe_png.assert_awaited_once_with(sanitized, "Que vois-tu ?")
        self.assertEqual(self.fake.prompts, [])
        self.assertEqual(self.reply_log, [])
        self.assertEqual(self.runtime.metrics.summary()[0]["modality"], "image")
        with self.assertRaises(ValueError):
            private_png(base64.b64encode(png[:-1]).decode())
        with self.assertRaises(ValueError):
            PrivatePerception(SimpleNamespace(local_only=False, describe_png=AsyncMock()))

    async def test_receipt_requires_same_turn_session_and_finished_audio_no_second_generation(self):
        route = "/api/chat/receipt"
        headers = self.headers("application/json")
        status, _, _ = await self.request("POST", route, body=b"{}")
        self.assertEqual(status, 401)
        body = json.dumps({"session": "proof-session", "text": "Question privée", "speak": True}).encode()
        with patch("src.jade_runtime.turn_logging.summary") as observed:
            status, data, _ = await self.request("POST", "/api/chat", body=body, headers=headers)
            self.assertEqual(status, 200)
            ref = json.loads(data)["turn_ref"]

            async def submit(event, session="proof-session"):
                status, data, _ = await self.request("POST", route,
                    body=json.dumps({"event": event, "ref": ref}).encode(),
                    headers={**headers, "X-Jade-Session": session})
                return status, json.loads(data).get("status")

            self.assertEqual(await submit("invented"), (400, None))
            self.assertEqual(await submit("audio_ended", "wrong-thread"), (200, "ignored"))
            self.assertEqual(await submit("text_received"), (200, "accepted"))
            self.assertEqual(self.mobile.deliveries.status(ref), "received")
            self.assertEqual(await submit("audio_ended"), (200, "accepted"))
            self.assertEqual(await submit("audio_ended"), (200, "ignored"))
            self.assertEqual(await submit("text_received"), (200, "ignored"))
            self.assertEqual(self.mobile.deliveries.status(ref), "played")
            evidence = [c.kwargs for c in observed.call_args_list if c.args == ("delivery_evidence",)]
        self.assertEqual([x["evidence"] for x in evidence],
                         ["mobile_writer_drained"] * 2 + ["pwa_reply_received", "web_audio_ended"])
        self.assertTrue(all(item["turn"] == 1 for item in evidence))
        self.assertNotIn(ref, str(evidence))
        self.assertNotIn("Question privée", str(evidence))
        self.assertEqual(len(self.reply_log), 1)
        for i in range(64):
            self.mobile.deliveries.sent_text(str(i), "other-thread", None)
        self.assertEqual(self.mobile.deliveries.status(ref), "saved")

    async def test_http_write_proof_is_correlated_and_never_audition(self):
        with patch("src.jade_runtime.turn_logging.summary") as observed:
            for streaming in (False, True):
                headers = self.headers("application/json")
                if streaming:
                    headers["X-Jade-Stream"] = "1"
                body = json.dumps({"session": "proof-session", "text": "Question privée",
                                   "speak": True}).encode()
                status, _, _ = await self.request("POST", "/api/chat", body=body, headers=headers)
                self.assertEqual(status, 200)
            evidence = [c.kwargs for c in observed.call_args_list if c.args == ("delivery_evidence",)]
        self.assertEqual([(x["turn"], x["destination"]) for x in evidence],
                         [(1, "mobile_text"), (1, "mobile_audio"),
                          (2, "mobile_text"), (2, "mobile_audio")])
        self.assertTrue(all(x["delivery_stage"] == "server_write_completed"
                            and x["evidence"] == "mobile_writer_drained" for x in evidence))
        self.assertNotIn("Question privée", str(evidence))

    async def test_explicit_provider_declared_without_pcm_is_not_called(self):
        self.mobile.adapter_mode = True
        self.fake.supports_streaming = False
        def unexpected(*args, **kwargs):
            self.fail("undeclared PCM capability was invoked")
        self.fake.stream_speech_pcm = unexpected
        body = json.dumps({"session": "proof-adapter", "text": "Bonjour", "speak": True}).encode()
        status, response, _ = await self.request("POST", "/api/chat", body=body,
            headers={**self.headers("application/json"), "X-Jade-Stream": "1"})
        self.assertEqual(status, 200)
        self.assertIn(b'"type":"wav"', response)
        self.assertNotIn(b'"type":"pcm"', response)
        self.assertEqual(len(self.fake.speeches), 1)

    async def test_optional_private_notebook_keeps_exact_origin_and_no_model_on_fallback(self):
        route = "/assets/carnet.html"
        self.assertEqual((await self.request("GET", route))[0], 404)
        origin = "https://relay.example.ts.net:9443"
        self.mobile.notebook_origin = origin
        for route in [route, "/assets/salon.html"]:
            status, data, raw = await self.request("GET", route, headers=self.headers("application/json"))
            self.assertEqual(status, 200)
            self.assertIn(b'data-origin="' + origin.encode() + b'"', data)
            self.assertIn(b"connect-src 'self' blob: " + origin.encode() + b";", raw)
            self.assertNotIn(b"x" * 40, raw)
            if route.endswith("carnet.html"):
                self.assertNotIn(b"avatar", data)
                self.assertNotIn(b"app.js", data)
        unsafe = MobileGateway(self.runtime, self.fake, token="x" * 40,
                               owner_login="owner@example.invalid",
                               public_origin="https://phone.example.ts.net",
                               notebook_origin=origin + "/wrong")
        self.assertEqual(unsafe.notebook_origin, "")

    async def test_salon_document_requires_token_but_login_does_not(self):
        status, body, _ = await self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'id="auth-form"', body)
        self.assertNotIn(b'id="avatar-container"', body)
        status, _, _ = await self.request("GET", "/assets/salon.html")
        self.assertEqual(status, 401)
        status, body, _ = await self.request(
            "GET", "/assets/salon.html",
            headers={"Authorization": "Bearer " + "x" * 40})
        self.assertEqual(status, 200)
        self.assertIn(b'id="avatar-container"', body)

    async def test_login_handshake_auth_and_origin(self):
        status, _, _ = await self.request(
            "POST", "/api/auth", body=b"{}",
            headers={"Content-Type": "application/json"})
        self.assertEqual(status, 401)
        status, _, _ = await self.request(
            "POST", "/api/auth", body=b"{}",
            headers={**self.headers("application/json"),
                     "Authorization": "Bearer " + "z" * 40})
        self.assertEqual(status, 401)
        status, _, _ = await self.request(
            "POST", "/api/auth", body=b"{}",
            headers={**self.headers("application/json"),
                     "Origin": "https://evil.example"})
        self.assertEqual(status, 403)
        status, _, _ = await self.request(
            "POST", "/api/auth", body=b'{"other":true}',
            headers=self.headers("application/json"))
        self.assertEqual(status, 400)
        status, body, raw = await self.request(
            "POST", "/api/auth", body=b"{}", headers=self.headers("application/json"))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"status": "ok"})
        self.assertIn(b"Cache-Control: no-store", raw)

    async def test_billing_requires_auth_and_validates_requests(self):
        self.mobile.billing.get = AsyncMock(return_value={"status": "ok", "month": {"usd": "1.25"}})
        status, _, _ = await self.request("POST", "/api/billing", body=b"{}",
                                         headers={"Content-Type": "application/json"})
        self.assertEqual(status, 401)
        self.mobile.billing.get.assert_not_awaited()
        status, _, _ = await self.request("POST", "/api/billing", body=b'{"refresh":"yes"}',
                                         headers=self.headers("application/json"))
        self.assertEqual(status, 400)
        status, body, raw = await self.request("POST", "/api/billing", body=b'{"refresh":true}',
                                               headers=self.headers("application/json"))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["month"]["usd"], "1.25")
        self.assertIn(b"Cache-Control: no-store", raw)
        self.mobile.billing.get.assert_awaited_once_with(refresh=True)

    async def test_world_weather_post_requires_authenticated_private_origin(self):
        route = "/api/world/weather"
        body = b'{"action":"weather","latitude":48.86,"longitude":2.29}'
        expected = {"status": "ready", "condition": "rain", "observed_at": 1800000000,
                    "expires_at": 1800000900, "source": "open-meteo"}
        self.mobile.world_weather.request = lookup = AsyncMock(return_value=expected)
        self.mobile.owner_login = "local-owner"
        self.mobile.public_origin = "https://jade.example.ts.net"
        owner = {"Tailscale-User-Login": "local-owner",
                 "Origin": self.mobile.public_origin, "Content-Type": "application/json"}
        authorized = {**owner, "Authorization": "Bearer " + "x" * 40}
        self.assertEqual((await self.request("POST", route, body=body, headers=owner))[0], 401)
        self.assertEqual((await self.request("POST", route, body=body, headers={
            **authorized, "Tailscale-User-Login": "other-owner",
        }))[0], 403)
        self.assertEqual((await self.request("POST", route, body=body, headers={
            **authorized, "Origin": "https://other.example.ts.net",
        }))[0], 403)
        lookup.assert_not_awaited()

        status, response, raw = await self.request("POST", route, body=body, headers=authorized)
        self.assertEqual((status, json.loads(response)), (200, expected))
        self.assertIn(b"Cache-Control: no-store", raw)
        lookup.assert_awaited_once_with(json.loads(body))

    async def test_idle_occupation_shares_the_existing_room_sync(self):
        now = 200
        actions = self.runtime.runtime_actions = RuntimeActions(clock=lambda: now)
        await actions.room.report({"room": "living"})
        async def view():
            return json.loads((await self.request("GET", "/api/avatar/presentation",
                                                   headers=self.headers("application/json")))[1])
        self.assertNotIn("occupation", await view())
        now += 90
        self.assertEqual((await view())["occupation"]["kind"], "drawing")
        actions.home.interact()
        self.assertNotIn("occupation", await view())

    async def test_dressing_reports_are_scoped_and_resolve_matched_accessories(self):
        actions = self.runtime.runtime_actions = RuntimeActions()
        headers = self.headers("application/json") | {"X-Jade-Session": "phone_thread"}
        event = {"version": 1, "instance": "body_test_first", "sequence": 1, "model": "r21",
                 "phase": "idle", "intent": "neutral", "visible": True}
        look = dict(outfit="winter", hair="floral-long-bob", shoes="auto", jewels="auto", local=False,
                    section="outfit", proposal=["outfit", "gothic"])

        async def submit(view, **values):
            body = {**event, "wardrobe": view, **values}
            result = await self.request("POST", "/api/body-state", headers=headers, body=json.dumps(body).encode())
            return result[0]

        for invalid in ({"outfit": "local"}, {"hair": "command"}, {"section": ["shoes"]},
                        {"proposal": ["hair", "auto"]}, {"proposal": ["outfit", "local"]},
                        {"proposal": ["jewels", "invented"]}, {"extra": "never sent to the model"}):
            self.assertEqual(await submit({**look, **invalid}), 400)
        self.assertEqual(await submit(look, model="jade-3d"), 400)
        self.assertEqual(await submit(look), 200)
        request = json.dumps(dict(operation="body_state", target="", value="", offset=0))
        for platform in ("mobile", "discord_voice", "discord", "twitch", "console", "microphone", "local_http"):
            incoming = Incoming(platform, "Alice", "Et celle-ci ?", channel="phone_thread")
            state = (await actions.for_turn(incoming)(request))["wardrobe"]
            self.assertEqual(state["wearing"], {"outfit": "Cozy hiver", "hair": "Carré long",
                             "shoes": "Chaussons", "jewels": "Sans bijoux"})
            self.assertEqual(state["proposal"]["would_wear"]["shoes"], "Bottines noires")
            self.assertEqual(state["proposal"]["would_wear"]["jewels"], "Parure rubis")
            self.assertNotIn("Local", state["catalogue"]["Tenue"])
            self.assertNotIn("phone_thread", str(state))
            self.assertIn("Cozy hiver", actions.note(incoming).catalog())
            self.assertIn("Robe rétro gothique", actions.note(incoming).catalog())
        headers["X-Jade-Session"] = "tablet_thread"
        self.assertEqual(await submit({**look, "local": True, "outfit": "local", "proposal": None},
                                      instance="body_test_tablet"), 200)
        self.assertEqual(actions.body.wardrobe()["status"], "ambigu")
        incoming = Incoming("mobile", "Alice", "Et là ?", channel="tablet_thread")
        self.assertEqual(actions.body.wardrobe(incoming)["wearing"]["outfit"], "Local")
        self.assertEqual(actions.body.wardrobe(incoming)["wearing"]["shoes"], "Pieds nus")
        self.assertIsNone(actions.body.wardrobe(incoming)["proposal"])

    async def test_dressing_offer_survives_a_lost_poll_and_stops_on_receipt(self):
        actions = self.runtime.runtime_actions = RuntimeActions()
        headers = self.headers("application/json") | {"X-Jade-Session": "phone_thread", "X-Jade-Body": "body_test_first"}
        view = dict(outfit="winter", top="winter", bottom="winter", layers=["cardigan"], hair="classic",
                    shoes="auto", jewels=["drops"], local=False, section="", proposal=None)
        event = dict(version=1, instance="body_test_first", sequence=1, model="r21", phase="idle",
                     intent="neutral", visible=True, wardrobe=view, canDress=True)
        async def poll():
            return json.loads((await self.request("GET", "/api/avatar/presentation", headers=headers))[1])
        async def post():
            status, _, _ = await self.request("POST", "/api/body-state", headers=headers, body=json.dumps(event).encode())
            self.assertEqual(status, 200)
        await post()
        incoming = Incoming("mobile", "Alice", "Garde le pull", channel="phone_thread")
        call = dict(operation="wardrobe_set", target="bottom", value="base", offset=0)
        self.assertEqual((await actions.for_turn(incoming)(json.dumps(call)))["status"], "demandé")
        first = (await poll())["fitting"]
        self.assertEqual(first["after"], "winter/winter/base/cardigan/auto/drops")
        self.assertEqual(first, (await poll())["fitting"])
        view["bottom"] = "base"
        event["sequence"] += 1
        await post()
        self.assertNotIn("fitting", await poll())

        # Current clients set the clip separately and confirm it from the next rendered frame.
        view.update(decoration="none")
        event["sequence"] += 1
        await post()
        look = json.dumps({"outfit": "rose", "decoration": "daisy", "remove": ["wrap"]})
        request = json.dumps(dict(call, target="look", value=look))
        self.assertEqual((await actions.for_turn(incoming)(request))["status"], "demandé")
        change = (await poll())["fitting"]
        self.assertEqual(change["before"], "winter/winter/base/cardigan/auto/drops/none")
        self.assertEqual(change["after"], "rose/rose/rose/ribbon,socks/auto/drops/daisy")
        view.update(outfit="rose", top="rose", bottom="rose", layers=["socks", "ribbon"], decoration="daisy")
        event["sequence"] += 1
        await post()
        self.assertNotIn("fitting", await poll())
        worn = actions.body.wardrobe(incoming)["wearing"]
        self.assertEqual(worn["decoration"], "Marguerite sauge")
        self.assertEqual(worn["top"], "Caraco ivoire")
        self.assertEqual(worn["shoes"], "Ballerines roses")

    async def test_requested_motion_delivers_once_to_visible_screen_and_waits_for_receipt(self):
        self.runtime.runtime_actions = actions = RuntimeActions()
        route = "/api/avatar/presentation"
        headers = self.headers("application/json") | {"X-Jade-Session": "phone_thread",
                                                       "X-Jade-Body": "body_test_first"}
        source = Incoming("mobile", "Goldaj", "Fais-moi un petit signe de tête", channel="phone_thread")
        other = Incoming("mobile", "Goldaj", "Regarde à gauche", channel="other_thread")
        request = json.dumps(dict(operation="body_motion", target="gesture", value="nod", offset=0))
        action = actions.for_turn(source)
        self.assertEqual((await action(request))["status"], "indisponible")
        body = {"version": 1, "instance": "body_test_first", "sequence": 1,
                "model": "r21", "phase": "idle", "intent": "neutral", "visible": True,
                "capabilities": ["gesture", "gaze", "reset", "intent"]}
        self.assertEqual((await self.request("POST", "/api/body-state", headers=headers,
                                           body=json.dumps(body).encode()))[0], 200)

        async def sync():
            return json.loads((await self.request("GET", route, headers=headers))[1])

        self.assertNotIn("motions", await sync())
        self.assertEqual((await actions.for_turn(other)(request))["status"], "indisponible")
        self.assertEqual((await action(request, call_id="abc"))["status"], "demandé")
        cue, = (await sync())["motions"]
        self.assertEqual(cue["command"], {"kind":"gesture", "value":"nod", "version":1})
        self.assertEqual((await action(request, call_id="abc"))["status"], "demandé")
        self.assertNotIn("motions", await sync())
        receipt = json.dumps({"motion": {"id": cue["id"], "status": "confirmed"}}).encode()
        wrong = headers | {"X-Jade-Session": "other_thread"}
        for client, expected in ((wrong,"ignored"), (headers,"accepted"), (headers,"ignored")):
            response = await self.request("POST", route, headers=client, body=receipt)
            self.assertEqual(json.loads(response[1])["status"], expected)
        state = await action(json.dumps(dict(operation="body_state", target="", value="", offset=0)))
        self.assertEqual(state["motion"]["recent"][0]["results"], ["confirmed"])
        self.assertNotIn("body_test_first", str(state))
        for platform in ("microphone","discord_voice","discord","twitch","console","local_http"):
            result = await actions.for_turn(Incoming(platform, "Alice", "Oui ?"))(request)
            self.assertEqual(result["status"], "demandé")
        self.assertEqual(len((await sync())["motions"]), 1)
        await actions.room.report({"room": "living"})
        gaze = json.dumps(dict(operation="body_motion", target="look_at", value="chess", offset=0))
        result = await actions.for_turn(source)(gaze)
        self.assertEqual(result["object"], "chess")
        episode = (await sync())["motions"][0]
        self.assertEqual(episode["command"]["kind"], "gaze")
        self.assertEqual(episode["focus"]["room"], "living")
        self.assertIn("chess", actions.home.state()["objects"])
        await actions.room.report({"room": "kitchen"})
        self.assertEqual((await actions.for_turn(source)(gaze))["status"], "indisponible")

    async def test_device_link_is_returned_once_to_its_target_and_reports_selection(self):
        self.runtime.runtime_actions = actions = RuntimeActions()
        route = "/api/avatar/presentation"
        headers = {**self.headers("application/json"), "X-Jade-Session": "phone_thread"}
        source = Incoming("mobile", "Goldaj", "directions", channel="phone_thread")
        await actions.devices.request(source, "route", "Port de Lille")
        self.assertNotIn("device", json.loads((await self.request("GET", route,
            headers={**headers, "X-Jade-Session": "another_phone"}))[1]))
        command = json.loads((await self.request("GET", route, headers=headers))[1])["device"]
        self.assertEqual(command["value"], "Port de Lille")
        for status, expected in (("displayed", "accepted"), ("selected", "accepted"), ("displayed", "ignored")):
            data = json.dumps({"device": {"id": command["id"], "status": status}}).encode()
            code, response, _ = await self.request("POST", route, headers=headers, body=data)
            self.assertEqual((code, json.loads(response)["status"]), (200, expected))
        self.assertNotIn("device", json.loads((await self.request("GET", route, headers=headers))[1]))
        self.assertEqual((await actions.devices.status())["recent"][0]["status"], "touché")

    async def test_phone_position_uses_the_authenticated_conversation_only(self):
        self.runtime.runtime_actions = actions = RuntimeActions()
        route = "/api/avatar/presentation"
        headers = self.headers("application/json")
        headers["X-Jade-Session"] = "phone_thread"
        source = Incoming("mobile", "Goldaj", "Où suis-je ?", channel="phone_thread")
        task = asyncio.create_task(actions.phone.consult(source, lambda: True))
        await asyncio.sleep(0)
        self.assertNotIn("position", json.loads((await self.request("GET", route,
            headers={**headers, "X-Jade-Session": "different_phone"}))[1]))
        _, body, _ = await self.request("GET", route, headers=headers)
        ticket = json.loads(body)["position"]
        self.assertFalse(ticket["display_only"])
        data = json.dumps({"position": {"id": ticket["id"], "status": "denied"}}).encode()
        self.assertEqual((await self.request("POST", route, headers=headers, body=data))[0], 200)
        self.assertEqual(await task, {"status": "denied"})

    async def test_presentation_room_follows_confirmed_manual_changes_and_ignores_stale_reports(self):
        route = "/api/avatar/presentation"
        self.runtime.runtime_actions = actions = RuntimeActions()
        headers = self.headers("application/json")

        async def submit(payload):
            code, data, _ = await self.request("POST", route, headers=headers, body=json.dumps(payload).encode())
            return code, json.loads(data)

        self.assertEqual((await self.request("GET", route))[0], 401)
        self.assertEqual((await submit({"room": "kitchen", "revision": None}))[1]["status"], "accepted")
        self.assertEqual((await submit({"room": "bedroom", "revision": None}))[1]["status"], "ignored")
        self.assertEqual(actions.room.observation()["room"], "kitchen")
        choice = actions.room.request("living")
        code, data, _ = await self.request("GET", route, headers=headers)
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(data), {"room": choice, "hairstyle": actions.hairstyle.current()})
        for payload in (None, [], {"room": []}, {"room": "roof"}, {"room": "living", "revision": False}):
            self.assertEqual((await submit(payload))[0], 400)
        self.assertEqual((await submit(choice))[1]["status"], "accepted")
        self.assertEqual((await submit({"room": "bedroom"}))[1]["status"], "accepted")
        self.assertEqual((await submit(choice))[1]["status"], "ignored")
        self.assertEqual(actions.room.observation()["room"], "bedroom")

    async def test_hairstyle_control_only_acknowledges_current_renderer_revision(self):
        route = "/api/avatar/hairstyle"
        self.runtime.runtime_actions = actions = RuntimeActions()
        self.mobile.owner_login = "local-owner"
        headers = dict(self.headers("application/json"), **{"Tailscale-User-Login": "local-owner"})
        owner = {"Tailscale-User-Login": "local-owner", "Content-Type": "application/json"}
        self.assertEqual((await self.request("GET", route, headers=self.headers("application/json")))[0], 403)
        self.assertEqual((await self.request("GET", route, headers=owner))[0], 401)
        self.assertEqual((await self.request("POST", route, body=b'{"style":"classic"}', headers=owner))[0], 401)

        async def submit(payload):
            status, body, _ = await self.request("POST", route, body=json.dumps(payload).encode(),
                                                 headers=headers)
            return status, json.loads(body)

        status, body, raw = await self.request("GET", route, headers=headers)
        self.assertEqual((status, json.loads(body)), (200, {"style": None, "revision": None}))
        self.assertIn(b"Cache-Control: no-store", raw)
        for payload in ({"style": 1}, {"style": "r20"}, {"style": "classic", "revision": True},
                        {"style": "classic", "model": "r21"}):
            self.assertEqual((await submit(payload))[0], 400)
        self.assertEqual(actions.hairstyle.observation()["status"], "inconnu")

        status, original = await submit({"style": "classic"})
        self.assertEqual(status, 200)
        self.assertEqual(await submit({"style": "classic"}), (200, original))
        style = await actions.for_turn(Incoming("discord_voice", "Goldaj", "Mets ton carré fleuri."))(
            json.dumps({"operation": "hairstyle_set", "target": "", "value": "floral-long-bob", "offset": 0}))
        self.assertEqual(style["status"], "demandé")
        status, body, _ = await self.request("GET", route, headers=headers)
        command = json.loads(body)
        self.assertEqual((status, command["style"]), (200, "floral-long-bob"))
        self.assertNotEqual(command["revision"], original["revision"])
        self.assertEqual(await submit(original), (200, {"status": "ignored"}))
        self.assertEqual(actions.hairstyle.observation()["status"], "demandé")
        self.assertEqual(await submit(command), (200, {"status": "accepted"}))
        self.assertEqual(actions.hairstyle.observation()["status"], "rapporté")

    async def test_discord_live_settings_require_owner_auth_and_a_boolean(self):
        route = "/api/discord/live"
        self.mobile.owner_login = "local-owner"
        headers = dict(self.headers("application/json"), **{"Tailscale-User-Login": "local-owner"})
        policy = AsyncMock()
        adapter = AsyncMock()
        self.mobile.discord_live_policy, self.mobile.discord_live_adapter = policy, adapter
        summary = {"enabled": False, "month": "2026-11", "minutes": 2.5, "partial": False}
        policy.mobile_settings.return_value = summary
        self.assertEqual((await self.request("GET", route, headers=self.headers("application/json")))[0], 403)
        owner = {"Tailscale-User-Login": "local-owner", "Content-Type": "application/json"}
        self.assertEqual((await self.request("GET", route, headers=owner))[0], 401)
        self.assertEqual((await self.request("POST", route, body=b'{"enabled":false}', headers=owner))[0], 401)
        policy.mobile_settings.assert_not_awaited()
        for payload in (b'{"enabled":"false"}', b'{"enabled":0}', b'{', b'{"enabled":false,"extra":true}'):
            self.assertEqual((await self.request("POST", route, body=payload, headers=headers))[0], 400)
        policy.mobile_settings.assert_not_awaited()
        status, body, raw = await self.request("GET", route, headers=headers)
        self.assertEqual((status, json.loads(body)), (200, summary))
        self.assertIn(b"Cache-Control: no-store", raw)
        policy.mobile_settings.assert_awaited_once_with(None)
        status, body, _ = await self.request("POST", route, body=b'{"enabled":false}', headers=headers)
        self.assertEqual((status, json.loads(body)), (200, summary))
        policy.mobile_settings.assert_any_await(False)
        adapter.apply_owner_preference.assert_awaited_once_with(False)

    async def test_stream_settings_require_owner_auth_and_strict_boolean(self):
        route = "/api/stream"
        self.mobile.owner_login = "local-owner"
        headers = dict(self.headers("application/json"), **{"Tailscale-User-Login": "local-owner"})
        owner = {"Tailscale-User-Login": "local-owner", "Content-Type": "application/json"}
        self.assertEqual((await self.request("GET", route, headers=self.headers("application/json")))[0], 403)
        self.assertEqual((await self.request("GET", route, headers=owner))[0], 401)
        self.assertEqual((await self.request("POST", route, body=b'{"enabled":true}', headers=owner))[0], 401)
        status, body, _ = await self.request("GET", route, headers=headers)
        self.assertEqual((status, json.loads(body)["available"]), (200, False))
        control = AsyncMock()
        from unittest.mock import Mock
        summary = {"available": True, "enabled": True, "state": "active", "reason": ""}
        control.status = Mock(return_value=summary)
        control.set_enabled.return_value = summary
        self.mobile.stream_control = control
        for payload in (b'{"enabled":"true"}', b'{"enabled":1}', b'{"enabled":true,"speaker":42}'):
            self.assertEqual((await self.request("POST", route, body=payload, headers=headers))[0], 400)
        control.set_enabled.assert_not_awaited()
        status, body, _ = await self.request("GET", route, headers=headers)
        self.assertEqual((status, json.loads(body)), (200, summary))
        status, body, _ = await self.request("POST", route, body=b'{"enabled":true}', headers=headers)
        self.assertEqual((status, json.loads(body)), (200, summary))
        control.set_enabled.assert_awaited_once_with(True)

    async def test_native_account_status_uses_existing_owner_and_follows_unlink(self):
        store = MemoryStore(Path(self.temp.name) / "native-links.sqlite3")
        owner, target = ("microphone", "goldaj"), ("discord", "90123456")
        store.enable(owner)
        store.enable(target)
        store.enable(("discord", "90123457"))
        memory = MemoryService(store, self.fake)
        self.runtime.memory_service = memory
        self.addAsyncCleanup(memory.close)

        async def linked():
            status, body, _ = await self.request(
                "GET", "/api/android/info", headers=self.headers("application/json"))
            self.assertEqual(status, 200)
            self.assertNotIn(b"9012345", body)
            return json.loads(body)["linked_accounts"]

        self.assertEqual(await linked(), {"discord": 0, "twitch": 0})
        self.assertTrue(store.complete_link(target, store.begin_link(owner, target=target)))
        self.assertTrue(store.is_goldaj(target))
        self.assertEqual(await linked(), {"discord": 1, "twitch": 0})
        self.assertEqual(await linked(), {"discord": 1, "twitch": 0})
        self.assertTrue(store.unlink(target))
        self.assertEqual(await linked(), {"discord": 0, "twitch": 0})

    async def test_owner_link_endpoint_binds_target_without_public_token_issuance(self):
        store = MemoryStore(Path(self.temp.name) / "linked.sqlite3")
        owner, target = ("microphone", "goldaj"), ("twitch", "6001")
        store.enable(owner)
        store.enable(target)
        memory = MemoryService(store, self.fake)
        self.runtime.memory_service = memory
        payload = json.dumps({"platform": "twitch", "account_id": "6001"}).encode()
        bad_status, _, _ = await self.request(
            "POST", "/api/link", body=payload,
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer " + "z" * 40})
        self.assertEqual(bad_status, 401)
        status, body, raw = await self.request(
            "POST", "/api/link", body=payload,
            headers=self.headers("application/json"))
        self.assertEqual(status, 200)
        self.assertIn(b"Cache-Control: no-store", raw)
        code = json.loads(body)["code"]
        self.assertEqual(json.loads(body)["expires_in_seconds"], 300)
        self.assertTrue(code.startswith("v1.twitch.6001."))
        unauthorized = await memory.command(Incoming(
            "twitch", "someone", "!jade-memoire confirmer " + code,
            account_id="6002"))
        self.assertIn("non destiné", unauthorized.text)
        confirmed = await memory.command(Incoming(
            "twitch", "owner", "!jade-memoire confirmer " + code,
            account_id="6001"))
        self.assertIn("associés", confirmed.text)
        self.assertEqual(store.account(owner), store.account(target))
        repeated = await memory.command(Incoming(
            "twitch", "owner", "!jade-memoire confirmer " + code,
            account_id="6001"))
        self.assertIn("refusée", repeated.text)
        await memory.close()

    async def test_recent_mobile_turn_is_a_read_only_receipt_not_another_conversation(self):
        from datetime import datetime, timedelta, timezone
        from src.jade_runtime.conversation_resume import live_history_text

        route = "/api/chat/recent"
        headers = self.headers("application/json")
        status, _, _ = await self.request("POST", route, body=b"{}")
        self.assertEqual(status, 401)
        status, _, _ = await self.request("POST", route, headers=headers, body=b'{"channel":"discord"}')
        self.assertEqual(status, 400)
        status, data, _ = await self.request("POST", route, headers=headers, body=b"{}")
        self.assertEqual((status, json.loads(data)["status"]), (200, "disabled"))
        text = "Bonjour Jade"
        body = json.dumps({"text": text, "session": "m-123456789012", "speak": False}).encode()
        status, data, _ = await self.request("POST", "/api/chat", body=body, headers=headers)
        self.assertEqual(status, 200)
        reply = json.loads(data)
        store = MemoryStore(Path(self.temp.name) / "resume.sqlite3")
        owner = ("microphone", "goldaj")
        store.enable(owner)
        self.runtime.memory_service = MemoryService(store, self.fake)

        async def recent():
            status, data, raw = await self.request("POST", route, headers=headers, body=b"{}")
            self.assertEqual(status, 200)
            self.assertIn(b"Cache-Control: no-store", raw)
            return json.loads(data)["turn"]

        def save(mid, answer, *, source="mobile", age=0):
            when = (datetime.now(timezone.utc) - timedelta(hours=age)).isoformat() if age else None
            self.assertTrue(store.append_conversation_turn(
                owner, "person", source_platform=source, message_id=mid, assistant_observed_at=when,
                user_content="Goldaj (mobile): " + text, assistant_content=answer))

        save("live-old", "Hier", age=25)
        self.assertIsNone(await recent())
        save(self.reply_log[0].source.message_id, reply["reply"])
        save("local", "Micro local", source="microphone")
        save("live-delayed", "Session terminée avant", age=1)
        turn = await recent()
        self.assertEqual(turn["delivery"], "sent")
        self.assertEqual(turn["ref"], reply["turn_ref"])
        self.assertEqual((turn["question"], turn["reply"]), (text, reply["reply"]))
        self.assertTrue(self.mobile.deliveries.confirm(turn["ref"], "m-123456789012", "text_received"))
        self.assertEqual((await recent())["delivery"], "received")
        self.assertFalse(self.mobile.deliveries.confirm(turn["ref"], "m-123456789012", "audio_ended"))
        from src.jade_runtime.conversation_resume import MobileDeliveries
        self.mobile.deliveries = MobileDeliveries()  # no client proof after a restart
        self.assertEqual((await recent())["delivery"], "saved")
        for mid, assistant, expected in (
                ("live-1", {"text": "OK", "playback": "drained"}, "live_drained"),
                ("live-2", {"text": "OK", "playback": "partial", "status": "interrupted"}, "live_interrupted"),
                ("live-3", {"text": "OK", "playback": None, "status": "done"}, "live_unknown"),
                ("live-4", None, "live_pending")):
            save(mid, live_history_text(assistant))
            turn = await recent()
            self.assertEqual((turn["delivery"], turn["reply"]), (expected, "OK" if assistant else ""))
        self.assertEqual(len(self.fake.prompts), 1)
        self.assertEqual(len(self.reply_log), 1)
        await self.runtime.memory_service.close()
        self.runtime.memory_service = None

    async def test_chat_response_is_one_goldaj_identity_and_intent(self):
        payload = json.dumps({"text":"Jade, bonjour", "session":"m-123456789012",
                              "speak":False}).encode()
        status, body, raw = await self.request(
            "POST", "/api/chat", body=payload,
            headers=self.headers("application/json"))
        self.assertEqual(status, 200)
        self.assertIn(b"Cache-Control: no-store", raw)
        data = json.loads(body)
        self.assertEqual(data["reply"], "Bonjour papa, je t'écoute.")
        self.assertEqual(data["intent"], "tender")
        self.assertIsNone(data["audio_wav_b64"])
        self.assertEqual(self.reply_log[0].source.platform, "mobile")
        self.assertEqual(self.reply_log[0].source.author, "Goldaj")
        self.assertEqual(self.reply_log[0].source.input_modality, "text")
        self.assertIn("créateur et le père", str(self.fake.prompts[0]))
        self.assertEqual(planned_destinations(self.reply_log[0], mobile=True),
                         ("mobile_text",))

        # Same conversation/session even though next turn comes from the mic.
        voice_status, voice_body, _ = await self.request(
            "POST", "/api/voice", body=wav16(),
            headers={**self.headers("audio/wav"), "X-Jade-Session":"m-123456789012"})
        self.assertEqual(voice_status, 200)
        voice = json.loads(voice_body)
        self.assertEqual(voice["transcript"], "Tu m'entends, Jade ?")
        self.assertEqual(self.reply_log[1].source.platform, "mobile")
        self.assertEqual(self.reply_log[1].source.input_modality, "voice")
        self.assertEqual(self.reply_log[1].source.session,
                         self.reply_log[0].source.session)
        self.assertIn("Jade, bonjour", str(self.fake.prompts[1]))
        self.assertEqual(base64.b64decode(voice["audio_wav_b64"]), wav16())
        self.assertEqual(self.fake.speeches[-1][1], "tender")
        self.assertEqual(planned_destinations(self.reply_log[1], mobile=True),
                         ("mobile_text", "mobile_audio"))

    async def test_runtime_llm_failure_returns_503_without_waiting_for_gateway_timeout(self):
        async def failed_dialogue(messages):
            raise RuntimeError("synthetic provider failure")
        self.fake.complete = failed_dialogue
        payload = json.dumps({"text":"Jade, écoute",
                              "session":"m-123456789012", "speak":True}).encode()
        # The HTTP client itself times out in 4 seconds. A gateway that waits
        # 55 seconds after an LLM failure would fail this offline test.
        status, body, _ = await self.request(
            "POST", "/api/chat", body=payload,
            headers=self.headers("application/json"))
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(body)["error"], "Jade indisponible")
        self.assertEqual(json.loads(body)["incident_code"], "unavailable")
        self.assertIn("indisponible", json.loads(body)["message"])
        self.assertNotIn("synthetic provider", str(json.loads(body)))
        self.assertFalse(self.fake.speeches)
        self.assertFalse(self.mobile.pending)

    async def test_gateway_timeout_cancels_queued_paid_work(self):
        entered = asyncio.Event()
        released = asyncio.Event()

        async def slow_dialogue(messages):
            entered.set()
            try:
                await asyncio.sleep(3)
            finally:
                released.set()
            return "[INTENT:neutral] Ne doit jamais être diffusé."

        self.fake.complete = slow_dialogue
        self.mobile.request_timeout = 0.15
        payload = json.dumps({"text":"Jade, test d'expiration",
                              "session":"m-123456789012", "speak":False}).encode()
        status, body, _ = await self.request(
            "POST", "/api/chat", body=payload,
            headers=self.headers("application/json"))
        self.assertTrue(entered.is_set())
        self.assertEqual(status, 504)
        self.assertEqual(json.loads(body)["incident_code"], "timeout")
        await asyncio.wait_for(released.wait(), 1)
        await asyncio.wait_for(self.runtime.idle(), 1)
        self.assertFalse(self.reply_log)
        self.assertFalse(self.mobile.pending)
        self.assertFalse(self.fake.speeches)

    async def test_same_choice_reaches_classic_mobile_before_voice_with_clean_text(self):
        async def answer(messages):
            self.fake.prompts.append(messages)
            return "[INTENT:serious|wave|left] Un petit salut."

        self.fake.complete = answer
        for streaming in (False, True):
            payload = json.dumps({"text":"Fais-moi signe en restant sérieuse.",
                                  "session":"proof-gestures", "speak":True}).encode()
            headers = self.headers("application/json")
            if streaming:
                headers["X-Jade-Stream"] = "1"
            status, body, _ = await self.request("POST","/api/chat",body=payload,headers=headers)
            self.assertEqual(status, 200)
            if streaming:
                stream = [json.loads(row) for row in body.splitlines() if row.startswith(b"{")]
                data, = [e for e in stream if e.get("type") == "reply"]
                self.assertEqual(stream[0]["type"], "reply")
                self.assertTrue(any(event["type"] in ("wav","pcm") for event in stream[1:]))
            else:
                data = json.loads(body)
            self.assertEqual(data["gesture"], {"value":"wave", "side":"left"})
            self.assertEqual((data["intent"],data["reply"]), ("serious","Un petit salut."))
            self.assertEqual(self.fake.speeches[-1], ("Un petit salut.","serious"))
            self.assertIn("[INTENT:label|geste|côté]", self.fake.prompts[-1][0]["content"])
        self.assertEqual(len(self.fake.prompts), 2)
        self.assertEqual(len(self.fake.speeches), 2)

    async def test_chat_optional_audio_and_no_pc_double_play(self):
        payload = json.dumps({"text":"Jade, comment tu vas ?",
                              "session":"m-123456789012", "speak":True}).encode()
        status, body, _ = await self.request(
            "POST", "/api/chat", body=payload, headers=self.headers("application/json"))
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["audio_wav_b64"])
        self.assertEqual(len(self.fake.speeches), 1)

    async def test_mobile_deadline_preserves_text_once_for_json_and_stream(self):
        stopped = []
        async def stalled(text, *, intent="neutral"):
            try:
                await asyncio.Event().wait()
            finally:
                stopped.append(True)
        self.fake.synthesize_speech = stalled
        self.mobile.request_timeout = 1.5
        payload = json.dumps({"text": "Bonjour", "session": "proof-deadline", "speak": True}).encode()
        for streaming in (False, True):
            headers = self.headers("application/json")
            if streaming:
                headers["X-Jade-Stream"] = "1"
            status, body, _ = await self.request("POST", "/api/chat", body=payload, headers=headers)
            self.assertEqual(status, 200)
            if streaming:
                self.assertEqual(body.count(b'"type":"reply"'), 1)
                self.assertIn(b'"type":"audio_error"', body)
                self.assertIn(b'"type":"done"', body)
            else:
                self.assertTrue(json.loads(body)["audio_unavailable"])
                self.assertTrue(json.loads(body)["reply"])
        self.assertEqual(len(self.fake.prompts), 2)
        self.assertEqual(len(stopped), 2)

    async def test_optional_tts_failure_keeps_answer_and_explains_voice_failure(self):
        async def failed_tts(text, *, intent="neutral"):
            raise ConnectionError("private-user-api-key")
        self.fake.synthesize_speech = failed_tts
        payload = json.dumps({"text":"Jade, bonjour", "session":"m-123456789012",
                              "speak":True}).encode()
        status, body, _ = await self.request(
            "POST", "/api/chat", body=payload,
            headers=self.headers("application/json"))
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["reply"], "Bonjour papa, je t'écoute.")
        self.assertTrue(result["audio_unavailable"])
        self.assertEqual(result["audio_unavailable_reason"]["incident_code"], "connection")
        self.assertNotIn("private-user-api-key", str(result))
        self.assertEqual(len(self.fake.prompts), 1)  # Never regenerate text.

    async def test_owner_tailscale_identity_is_checked_for_all_files_and_api(self):
        self.mobile.owner_login = "creator@example.test"
        # The identity header is provided only by trusted Tailscale Serve.
        status, _, _ = await self.request("GET", "/")
        self.assertEqual(status, 403)
        status, _, _ = await self.request("GET", "/models/next/Jade.model3.json")
        self.assertEqual(status, 403)
        status, _, _ = await self.request(
            "GET", "/", headers={"Tailscale-User-Login":"someone@example.test"})
        self.assertEqual(status, 403)
        status, _, _ = await self.request(
            "GET", "/", headers={"Tailscale-User-Login":"creator@example.test"})
        self.assertEqual(status, 200)
        payload = json.dumps({"text":"Jade, salut", "session":"m-123456789012",
                              "speak":False}).encode()
        status, _, _ = await self.request("POST", "/api/chat", body=payload,
            headers=self.headers("application/json"))
        self.assertEqual(status, 403)
        status, _, _ = await self.request("POST", "/api/chat", body=payload,
            headers={**self.headers("application/json"),
                     "Tailscale-User-Login":"creator@example.test"})
        self.assertEqual(status, 200)

    async def test_tailscale_proxy_rewrites_host_but_browser_origin_is_public(self):
        self.mobile.owner_login = "creator@example.test"
        self.mobile.public_origin = "https://jade-pc.tail123.ts.net"
        payload = json.dumps({"text":"Jade, tu m'entends ?", "session":"m-123456789012",
                              "speak":False}).encode()
        # Host is the Go reverse-proxy backend (localhost), not the HTTPS
        # host seen by Chrome Android. Both owner and bearer are still required.
        status, body, _ = await self.request("POST", "/api/chat", body=payload,
            headers={**self.headers("application/json"),
                     "Tailscale-User-Login":"creator@example.test",
                     "Origin":"https://jade-pc.tail123.ts.net"})
        self.assertEqual(status, 200, body)
        status, _, _ = await self.request("POST", "/api/chat", body=payload,
            headers={**self.headers("application/json"),
                     "Tailscale-User-Login":"creator@example.test",
                     "Origin":"https://attacker.example"})
        self.assertEqual(status, 403)

    async def test_muted_voice_does_not_spend_tts(self):
        status, body, _ = await self.request(
            "POST", "/api/voice", body=wav16(),
            headers={**self.headers("audio/wav"),
                     "X-Jade-Session":"m-123456789012",
                     "X-Jade-Speak":"0"})
        self.assertEqual(status, 200)
        response = json.loads(body)
        self.assertEqual(response["transcript"], "Tu m'entends, Jade ?")
        self.assertIsNone(response["audio_wav_b64"])
        self.assertFalse(self.fake.speeches)
        self.assertEqual(planned_destinations(self.reply_log[-1], mobile=True),
                         ("mobile_text",))
        status, _, _ = await self.request(
            "POST", "/api/voice", body=wav16(),
            headers={**self.headers("audio/wav"),
                     "X-Jade-Session":"m-123456789012",
                     "X-Jade-Speak":"invalid"})
        self.assertEqual(status, 400)

    async def test_authentication_origin_and_bad_routes(self):
        body = json.dumps({"text":"Jade, bonjour", "session":"m-123456789012",
                           "speak":False}).encode()
        status, _, _ = await self.request("POST", "/api/chat", body=body,
            headers={"Content-Type":"application/json"})
        self.assertEqual(status, 401)
        status, _, _ = await self.request("POST", "/api/chat", body=body,
            headers={**self.headers("application/json"),
                     "Origin":"https://evil.example"})
        self.assertEqual(status, 403)
        status, _, _ = await self.request("POST", "/api/chat", body=body,
            headers={**self.headers("application/json"),
                     "Origin":f"http://127.0.0.1:{self.port}"})
        self.assertEqual(status, 200)
        status, _, _ = await self.request("GET", "/../.env")
        self.assertEqual(status, 404)
        status, _, _ = await self.request("POST", "/api/unknown", body=b"{}",
                                          headers=self.headers("application/json"))
        self.assertEqual(status, 404)
        status, _, _ = await self.request("GET", "/vendor/live2dcubismcore.min.js")
        self.assertEqual(status, 404)

    async def test_oversized_invalid_microphone_never_calls_stt(self):
        # Announce an oversized body without sending 1MB of unread data;
        # otherwise TCP may reset before the client can read HTTP 413.
        status, _, _ = await self.request(
            "POST", "/api/voice", body=b"",
            headers={**self.headers("audio/wav"), "X-Jade-Session":"m-123456789012",
                     "Content-Length":str(MAX_WAV + 1)})
        self.assertEqual(status, 413)
        status, _, _ = await self.request(
            "POST", "/api/voice", body=b"bad wav header" * 4,
            headers={**self.headers("audio/wav"), "X-Jade-Session":"m-123456789012"})
        self.assertEqual(status, 400)
        self.assertFalse(self.fake.transcripts)

    async def test_png_icons_satisfy_android_install_sizes(self):
        for dimension in (192, 512):
            with self.subTest(size=dimension):
                status, body, response = await self.request(
                    "GET", f"/icon-{dimension}.png")
                self.assertEqual(status, 200)
                self.assertTrue(body.startswith(b"\x89PNG\r\n\x1a\n"))
                self.assertEqual(int.from_bytes(body[16:20], "big"), dimension)
                self.assertEqual(int.from_bytes(body[20:24], "big"), dimension)
                self.assertIn(b"Content-Type: image/png", response)

    async def test_safe_application_and_portrait_assets_are_served(self):
        status, page, headers = await self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'id="auth-form"', page)
        self.assertNotIn(b'id="avatar-container"', page)
        self.assertNotIn(b'/vendor/', page)
        status, salon, _ = await self.request(
            "GET", "/assets/salon.html", headers=self.headers("application/json"))
        self.assertEqual(status, 200)
        self.assertIn(b'id="avatar-container"', salon)
        self.assertIn(b'/assets/room-bedroom-portrait.avif', salon)
        loader = (WEB_ROOT / "login-guard.js").read_text(encoding="utf-8")
        self.assertIn("/assets/room-motion.js", loader)
        status, image, response = await self.request("GET", "/assets/room-bedroom-portrait.avif")
        self.assertEqual(status, 200)
        self.assertEqual(image[4:12], b"ftypavif")
        self.assertIn(b"Content-Type: image/avif", response)
        status, image, response = await self.request("GET", "/assets/room-kitchen-portrait.avif")
        self.assertEqual(status, 200)
        self.assertEqual(image[4:12], b"ftypavif")
        self.assertIn(b"Content-Type: image/avif", response)
        self.assertIn(b'<option value="living">Salon</option>', salon)
        status, image, response = await self.request("GET", "/assets/room-living-portrait.avif")
        self.assertEqual(status, 200)
        self.assertEqual(image[4:12], b"ftypavif")
        self.assertIn(b"Content-Type: image/avif", response)
        self.assertIn(b'<option value="dressing">Dressing</option>', salon)
        status, image, response = await self.request("GET", "/assets/room-dressing-portrait.avif")
        self.assertEqual(status, 200)
        self.assertEqual(image[4:12], b"ftypavif")
        self.assertIn(b"Content-Type: image/avif", response)
        self.assertIn(b'id="dressing-controls"', salon)
        self.assertLess(loader.index("/assets/dressing.js"), loader.index("/assets/avatar.js"))
        for asset, kind in (("dressing.js", b"text/javascript"), ("dressing.svg", b"image/svg+xml")):
            code, payload, response = await self.request("GET", f"/assets/{asset}")
            self.assertEqual(code, 200)
            self.assertTrue(payload)
            self.assertIn(b"Content-Type: " + kind, response)
        for name in ("room-spring.webp", "room-backdrop.webp", "room-curtain.webp", "room-kitchen.webp"):
            self.assertNotIn(name.encode(), salon)
            code, _, _ = await self.request("GET", f"/assets/{name}")
            self.assertEqual(code, 404)
        self.assertIn(b"frame-ancestors 'none'", headers)
        self.assertIn(b"script-src 'self' 'wasm-unsafe-eval'", headers)
        self.assertNotIn(b" 'unsafe-eval'", headers)
        patch_url = "/vendor/pixi-unsafe-eval.min.js"
        self.assertLess(loader.index("/vendor/pixi.min.js"), loader.index(patch_url))
        self.assertLess(loader.index(patch_url), loader.index("/assets/avatar.js"))
        self.mobile.vendor_dir = Path(self.temp.name)
        (self.mobile.vendor_dir / "pixi-unsafe-eval.min.js").write_bytes(b"/* local patch */")
        status, patch, _ = await self.request("GET", patch_url)
        self.assertEqual((status, patch), (200, b"/* local patch */"))
        status, _, _ = await self.request("GET", "/assets/app.js")
        self.assertEqual(status, 200)

    async def test_invalid_token_and_missing_flags(self):
        with self.assertRaises(ValueError):
            Settings(mobile_enabled=True, mobile_token="x" * 40).validate()
        with self.assertRaises(ValueError):
            Settings(mobile_enabled=True, mobile_token="x" * 40,
                     mobile_owner_login="creator@example.test").validate()
        Settings(mobile_enabled=True, mobile_token="x" * 40,
                 mobile_owner_login="creator@example.test",
                 mobile_public_origin="https://jade-pc.tail123.ts.net").validate()
        with self.assertRaises(ValueError):
            MobileGateway(self.runtime, self.fake, token="short")
        with self.assertRaises(ValueError):
            Incoming("mobile", "Goldaj", "Jade", input_modality="unknown")
        with self.assertRaises(ValueError):
            Incoming("mobile", "Goldaj", "Jade", requested_speech="no")
        with self.assertRaises(ValueError):
            validate_wav(wav16(320001))
        validate_wav(wav16(1600))


class MobileExteriorTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_the_96_mobile_exteriors_are_served(self):
        mobile = MobileGateway(None, None, token="x" * 40)
        paths = {
            f"/assets/exterior/{season}/{weather}/{phase}.webp"
            for season in ("spring", "summer", "autumn", "winter")
            for weather in ("clear", "cloud", "fog", "rain", "snow", "storm")
            for phase in ("dawn", "day", "dusk", "night")
        }
        self.assertEqual(paths, {p for p in WEB_FILES if p.startswith("/assets/exterior/")})
        with patch.object(mobile, "_send", new_callable=AsyncMock) as send:
            for path in sorted(paths):
                with self.subTest(path=path):
                    await mobile._static(None, path)
                    _, status, data, mime = send.await_args.args
                    self.assertEqual((status, mime), (200, "image/webp"))
                    self.assertEqual((data[:4], data[8:12]), (b"RIFF", b"WEBP"))
                    self.assertLess(len(data), 500_000)
            for name in ("spring/clear/day.png", "winter/unknown/night.webp", "../icon.svg"):
                await mobile._static(None, "/assets/exterior/" + name)
                self.assertEqual(send.await_args.args[1], 404)


class MobileAppAssetsTests(unittest.TestCase):
    def test_pwa_assets_exist_and_do_not_store_bearer(self):
        for route, (filename, _) in WEB_FILES.items():
            self.assertTrue((WEB_ROOT / filename).is_file(), route)
        app = (WEB_ROOT / "app.js").read_text(encoding="utf-8")
        self.assertIn("getUserMedia", app)
        self.assertIn("audio/wav", app)
        self.assertIn("setMouth", app)
        self.assertNotIn("localStorage.", app.replace("localStorage, sessionStorage", ""))
        self.assertNotIn("https://cdn", app)
        web = (WEB_ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("manifest.webmanifest", web)
        self.assertNotIn("/vendor/live2dcubismcore.min.js", web)
        self.assertIn("/vendor/live2dcubismcore.min.js",
                      (WEB_ROOT / "login-guard.js").read_text(encoding="utf-8"))

    def test_public_r21_cellular_transport_when_node_is_installed(self):
        node = shutil.which("node")
        if node is None:
            self.skipTest("Node.js not installed")
        script = Path(__file__).resolve().with_name("mobile_r21_public_assets_test.js")
        process = subprocess.run([node, str(script)], capture_output=True, timeout=30)
        self.assertEqual(process.returncode, 0,
                         (process.stdout + process.stderr).decode("utf-8", "replace"))

    def test_js_syntax_when_node_is_installed(self):
        node = shutil.which("node")
        if node is None:
            self.skipTest("Node.js not installed")
        for name in ("avatar.js", "app.js", "room-motion.js", "sw.js"):
            with self.subTest(name=name):
                process = subprocess.run(
                    [node, "--check", str(WEB_ROOT / name)],
                    capture_output=True, timeout=8)
                self.assertEqual(process.returncode, 0, process.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()


class MobileClassicBusyTests(unittest.IsolatedAsyncioTestCase):
    async def test_same_thread_rejected_before_stt_or_llm_until_transfer_finishes(self):
        class Writer:
            def __init__(self):
                self.data = bytearray()
            def write(self, data):
                self.data.extend(data)
            async def drain(self):
                pass

        started, release = asyncio.Event(), asyncio.Event()
        fake = FakeOpenAI()
        mobile = MobileGateway(SimpleNamespace(), fake, token="x" * 40)
        calls = []
        async def conversation(incoming):
            from src.jade_runtime.messages import Reply
            calls.append(incoming.text)
            started.set()
            await release.wait()
            return Reply(incoming, "ok")
        mobile._conversation = conversation
        first = Writer()
        request = json.dumps({"text":"first", "session":"m-same123", "speak":False}).encode()
        work = asyncio.create_task(mobile._post(first, "/api/chat", {"content-type":"application/json"}, request))
        try:
            await asyncio.wait_for(started.wait(), 2)
            second = Writer()
            await mobile._post(second, "/api/voice",
                {"content-type":"audio/wav", "x-jade-session":"m-same123"}, wav16())
            self.assertIn(b"429", second.data)
            self.assertEqual(fake.transcripts, [])
            self.assertEqual(calls, ["first"])
        finally:
            release.set()
            await asyncio.wait_for(work, 2)
        self.assertFalse(mobile.classic_busy("m-same123"))
        third = Writer()
        await mobile._post(third, "/api/chat", {"content-type":"application/json"}, request)
        self.assertIn(b"200", third.data)
        self.assertEqual(calls, ["first", "first"])
