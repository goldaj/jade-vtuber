"""Synthetic, disposable phone profiles only. No provider, real QR or login."""
import base64
from concurrent.futures import ThreadPoolExecutor
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from src.jade_runtime.mobile_access import (
    DAY, MobileAccess, RECOVERY_TTL, TICKET_TTL, otp,
)


class MobileAccessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = MobileAccess(self.temp.name, "x" * 40, "owner", "https://jade.example.ts.net")
        self.clock = 1700000100
        mock = patch("src.jade_runtime.mobile_access.time.time", side_effect=lambda: self.clock)
        mock.start()
        self.addCleanup(mock.stop)
        salt, uri, self.recovery = self.store.prepare()
        qr = urlsplit(uri)
        self.assertEqual((qr.scheme, qr.hostname), ("otpauth", "totp"))
        self.seed = base64.b32decode(parse_qs(qr.query)["secret"][0])
        self.assertFalse(self.store.path.exists())
        self.assertFalse(self.store.enroll(salt, self.recovery, ""))
        self.assertTrue(self.store.enroll(salt, self.recovery, self.code()))
        self.assertEqual(self.unlock()[0], 401)  # Enrollment consumed that time step.
        self.clock += 30

    def code(self):
        return otp(self.seed, self.clock // 30)

    def unlock(self, code=None, remember=True):
        return self.store.exchange({"action": "unlock", "code": self.code() if code is None else code,
                                    "remember": remember}, {})

    @staticmethod
    def headers(header):
        return {"cookie": header.decode().split(";")[0].split(": ")[1]}

    def test_interop_and_no_secrets_in_the_database(self):
        # RFC 6238 Appendix B, last 6 digits of the SHA-1 vector at 59 seconds.
        self.assertEqual(otp(b"12345678901234567890", 1), "287082")
        status, data, header = self.unlock()
        self.assertEqual(status, 200)
        for flag in (b"Secure", b"HttpOnly", b"SameSite=Strict", b"Path=/", b"__Host-"):
            self.assertIn(flag, header)
        disk = self.store.path.read_bytes()
        for value in (self.seed, self.recovery.encode(), data["access"].encode(), b"x" * 40,
                      self.headers(header)["cookie"].split("=")[1].encode()):
            self.assertFalse(value in disk)

    def test_restart_expiry_renewal_and_forget(self):
        _, old, header = self.unlock()
        saved = self.headers(header)
        second = MobileAccess(self.temp.name, "x" * 40, "OWNER", self.store.origin)
        self.assertTrue(second.accepts(old["access"]))
        self.clock += TICKET_TTL
        self.assertFalse(second.accepts(old["access"]))
        self.assertEqual(second.exchange({"action": "resume"}, {})[0], 401)
        _, data, _ = second.exchange({"action": "resume"}, saved)
        self.assertTrue(self.store.accepts(data["access"]))
        _, _, cleared = second.exchange({"action": "forget"}, saved)
        self.assertIn(b"Max-Age=0", cleared)
        self.assertFalse(self.store.accepts(data["access"]))
        self.assertEqual(second.exchange({"action": "resume"}, saved)[0], 401)

    def test_active_call_renews_only_on_a_remembered_device(self):
        _, data, _ = self.unlock()
        self.clock += 30
        _, temporary, _ = self.unlock(remember=False)
        self.clock += TICKET_TTL - 120
        self.assertTrue(self.store.accepts(data["access"]))
        self.assertTrue(self.store.accepts(temporary["access"]))
        self.clock += 150
        self.assertTrue(self.store.accepts(data["access"]))
        self.assertFalse(self.store.accepts(temporary["access"]))

    def test_limits_and_profile_change(self):
        _, data, header = self.unlock()
        for args in (("x" * 40, "second", self.store.origin),
                     ("x" * 40, "owner", "https://second.example.ts.net"),
                     ("y" * 40, "owner", self.store.origin)):
            other = MobileAccess(self.temp.name, *args)
            self.assertFalse(other.enabled())
            self.assertFalse(other.accepts(data["access"]))
        for days in (29, 29, 29):
            self.clock += days * DAY
            self.assertEqual(self.store.exchange({"action": "resume"}, self.headers(header))[0], 200)
        self.clock += 3 * DAY
        self.assertEqual(self.store.exchange({"action": "resume"}, self.headers(header))[0], 401)

    def test_one_time_recovery_disconnects_old_devices(self):
        _, data, header = self.unlock()
        status, rescue, _ = self.unlock("-".join(self.recovery[i:i+4] for i in range(0, 32, 4)))
        self.assertEqual(status, 200)
        self.assertTrue(rescue["recovery"])
        self.assertFalse(rescue["remembered"])
        self.assertFalse(self.store.enabled())
        self.assertFalse(self.store.accepts(data["access"]))
        self.assertTrue(self.store.accepts(rescue["access"]))
        self.assertEqual(self.store.exchange({"action": "resume"}, self.headers(header))[0], 401)
        self.clock += RECOVERY_TTL
        self.assertFalse(self.store.accepts(rescue["access"]))
        self.assertEqual(self.unlock(self.recovery)[0], 401)
        self.assertEqual(self.unlock()[0], 401)

    def test_replay_and_lockout_survive_new_instances(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            codes = sorted(entry[0] for entry in pool.map(lambda _: self.unlock(remember=False), range(2)))
        self.assertEqual(codes, [200, 401])
        for _ in range(3):
            self.assertEqual(self.unlock()[0], 401)
        self.assertEqual(self.unlock()[0], 429)
        self.clock += 30
        again = MobileAccess(self.temp.name, "x" * 40, "owner", self.store.origin)
        payload = {"action": "unlock", "code": self.code(), "remember": False}
        self.assertEqual(again.exchange(payload, {})[0], 429)
        self.clock += 270
        _, data, header = self.unlock(remember=False)
        self.assertFalse(data["remembered"])
        self.assertIn(b"Max-Age=0", header)
        again.revoke()
        self.assertFalse(self.store.accepts(data["access"]))
