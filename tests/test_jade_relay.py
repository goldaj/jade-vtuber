"""Private, socket-activated notebook. Synthetic messages and identities only."""
import base64
import http.client
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import unittest

from tools import jade_relay as relay


class NotebookTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def test_supervised_child_reloads_only_the_optional_origin(self):
        import os
        from unittest.mock import patch
        from src.jade_runtime.config import _notebook_origin
        env = {"JADE_RUNNER_STOP_FILE": str(self.directory / "logs" / "runner-stop-test.flag")}
        file = self.directory / "notebook-origin.txt"
        with patch.dict(os.environ, env, clear=True), patch("src.jade_runtime.config.environ", return_value=""):
            self.assertEqual(_notebook_origin(), "")
            for name in ("before", "after"):
                endpoint = f"https://{name}.example.ts.net:9443"
                file.write_text(endpoint, encoding="utf-8")
                self.assertEqual(_notebook_origin(), endpoint)
            file.unlink()
            self.assertEqual(_notebook_origin(), "")

    def test_capacity_rejects_all_types_of_pressure(self):
        values = dict(free_mib=8192, available_mib=1500, load=(1, 1, 1), cpus=2)
        self.assertTrue(relay.can_work(**values))
        for override in (dict(free_mib=1200), dict(available_mib=500),
                         dict(load=(2, 1, 1)), dict(load=(0, 1.7, 1))):
            self.assertFalse(relay.can_work(**(values | override)))

    def test_store_survives_reopen_lost_responses_and_never_resurrects_a_recent_deletion(self):
        def apply(**kwargs):
            return relay.request(self.directory, json.dumps(kwargs).encode())
        box = base64.b64encode(b"opaque" * 800).decode()
        first = dict(id="0" * 32, box=box)
        for _ in range(2):
            self.assertEqual(apply(action="save", **first), (200, {"saved": True}))
        self.assertEqual(apply(action="list"), (200, {"notes": [first]}))
        for i in range(1, relay.LIMIT):
            self.assertEqual(apply(action="save", id=f"{i:032x}", box=box)[0], 200)
        self.assertEqual(apply(action="save", id="f" * 32, box=box)[0], 409)
        for _ in range(2):
            self.assertEqual(apply(action="remove", id=first["id"])[0], 200)
        self.assertEqual(apply(action="save", **first)[0], 409)
        self.assertEqual(apply(action="save", id="f" * 32, box=box)[0], 200)
        self.assertEqual(apply(action="save", id="message", box=box)[0], 400)
        self.assertEqual(apply(action="save", id="a" * 32, box="plaintext")[0], 400)
        self.assertEqual(apply(action="other")[0], 400)

    def test_actual_http_requires_both_private_identity_and_scoped_access(self):
        server = relay.Notebook(("127.0.0.1", 0), relay.Handler)
        self.addCleanup(server.server_close)
        server.state_dir = self.directory
        origin = "https://jade.example.ts.net"
        owner = "owner@example.invalid"
        proof = "Bearer " + "x" * 64
        server.auth = dict(origin=relay.digest(origin), owner=relay.digest(owner), proof=relay.digest(proof))
        server.ready = lambda: True
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .025})
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)

        body = b'{"action":"list"}'

        def post(method="POST", *, send_body=False, **headers):
            settings = {"Origin": origin, "Tailscale-User-Login": owner,
                        "Authorization": proof, "Content-Type": "application/json"}
            # OPTIONS carries no entity. For early rejections, wait for the
            # response after headers: an overloaded relay must not read the
            # payload. A late write after close races the Windows TCP stack.
            if method == "POST":
                settings["Content-Length"] = str(len(body))
            conn = http.client.HTTPConnection(*server.server_address, timeout=2)
            try:
                conn.request(method, "/v1/notes", body if send_body else None, settings | headers)
                result = conn.getresponse()
                return result.status, result.headers.get("Access-Control-Allow-Origin"), result.read()
            finally:
                conn.close()

        self.assertEqual(post(send_body=True), (200, origin, b'{"notes":[]}'))
        self.assertEqual(post("OPTIONS", Authorization="")[:2], (204, origin))
        self.assertEqual(post(Origin="https://elsewhere.invalid")[:2], (403, None))
        self.assertEqual(post(**{"Tailscale-User-Login":""})[0], 403)
        self.assertEqual(post(Authorization="")[0], 401)
        self.assertEqual(post(**{"Content-Length":"9000"})[0], 400)
        server.ready = lambda: False
        self.assertEqual(post()[:2], (503, origin))

    @unittest.skipUnless(shutil.which("node"), "Node unavailable")
    def test_phone_cipher_and_worker(self):
        subprocess.run(["node", str(Path(__file__).with_name("mobile_carnet_test.js"))],
                       check=True, timeout=25)
