"""Authenticator for the private salon. Enrollment and reset happen on the PC.

The phone receives a short-lived access ticket. When requested, only an
opaque, HttpOnly cookie lets the same browser obtain another ticket. The
database has neither the PC bearer, the OTP seed, nor reusable tickets.
"""
from __future__ import annotations

import asyncio
import base64
from contextlib import contextmanager
from hashlib import sha256
import hmac
from http.cookies import SimpleCookie, CookieError
import json
from pathlib import Path
import re
import secrets
import sqlite3
import time

DEVICE_ROUTE = "/api/auth/device"
COOKIE = "__Host-JadeDevice"
ACCESS = "jdt1."
DAY = 86400
REMEMBER = 30 * DAY
MAX_AGE = 90 * DAY
TICKET_TTL = 12 * 3600
RECOVERY_TTL = 30 * 60


def otp(seed: bytes, step: int) -> str:
    """RFC 6238, the default 6 digits, SHA-1, 30 seconds in Authenticator."""
    digest = hmac.digest(seed, step.to_bytes(8, "big"), "sha1")
    offset = digest[-1] & 15
    value = int.from_bytes(digest[offset:offset + 4], "big") & 0x7fffffff
    return f"{value % 1000000:06d}"


def _step(seed, code, now, last=-1):
    if not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code):
        return None
    current = now // 30
    matches = [n for n in (current, current - 1, current + 1)
               if n >= 0 and hmac.compare_digest(code, otp(seed, n))]
    if matches and min(matches) > last:
        return max(matches)
    return None


def _hash(value: str) -> bytes:
    return sha256(value.encode("ascii")).digest()


def _cookie(value="", ttl=0):
    return (f"Set-Cookie: {COOKIE}={value}; Path=/; Secure; HttpOnly; "
            f"SameSite=Strict; Max-Age={ttl}\r\n").encode("ascii")


def _remembered(headers):
    try:
        jar = SimpleCookie(headers.get("cookie", ""))
        if COOKIE in jar and re.fullmatch(r"[A-Za-z0-9_-]{43}", jar[COOKIE].value):
            return jar[COOKIE].value
    except CookieError:
        pass
    return ""


def _deny(status=401):
    return status, {"error": "access_denied"}, b""


class MobileAccess:
    """One private SQLite file per configured workstation. No network enrollment."""

    def __init__(self, directory, bearer, owner, origin):
        self.path = Path(directory) / "mobile-devices.sqlite3"
        self.origin = origin
        context = f"jade-mobile-v1\0{owner.strip().casefold()}\0{origin}".encode()
        self._key = hmac.digest(bearer.encode(), context, "sha256")
        self.profile = _hash(self._key.hex())

    def seed(self, salt):
        return hmac.digest(self._key, b"authenticator-v1\0" + salt, "sha256")[:20]

    def prepare(self):
        # Only the local GUI calls this. No enrollment survives cancellation.
        salt = secrets.token_bytes(32)
        secret = base64.b32encode(self.seed(salt)).decode()
        uri = ("otpauth://totp/Jade:Mobile?secret=" + secret
               + "&issuer=Jade&algorithm=SHA1&digits=6&period=30")
        return salt, uri, secrets.token_hex(16).upper()

    @contextmanager
    def _open(self, *, write=False, create=False):
        uri = self.path.resolve().as_uri() + ("?mode=rwc" if create else "?mode=rw")
        db = sqlite3.connect(uri, uri=True, timeout=.45)
        db.row_factory = sqlite3.Row
        try:
            with db:
                if write:
                    db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def enroll(self, salt, recovery, confirmation):
        step = _step(self.seed(salt), confirmation, int(time.time()))
        if step is None:
            return False
        with self._open(write=True, create=True) as db:
            db.execute("CREATE TABLE IF NOT EXISTS pairing(profile BLOB PRIMARY KEY, salt BLOB, "
                       "recovery BLOB, last_step INTEGER, failures INTEGER, locked_until INTEGER)")
            db.execute("CREATE TABLE IF NOT EXISTS browsers(id BLOB PRIMARY KEY, "
                       "created INTEGER, expiry INTEGER)")
            db.execute("CREATE TABLE IF NOT EXISTS tickets(id BLOB PRIMARY KEY, "
                       "browser BLOB, expiry INTEGER)")
            self._clear(db)
            db.execute("INSERT INTO pairing VALUES (?,?,?,?,0,0)",
                       (self.profile, salt, _hash(recovery), step))
        return True

    @staticmethod
    def _clear(db):
        db.execute("DELETE FROM pairing")
        db.execute("DELETE FROM browsers")
        db.execute("DELETE FROM tickets")

    def revoke(self):
        if self.path.is_file():
            with self._open(write=True) as db:
                self._clear(db)

    def enabled(self):
        try:
            if self.path.is_file():
                with self._open() as db:
                    return bool(db.execute("SELECT 1 FROM pairing WHERE profile=? AND salt IS NOT NULL",
                                           (self.profile,)).fetchone())
        except (OSError, sqlite3.Error):
            pass
        return False

    def accepts(self, ticket):
        if not ticket.startswith(ACCESS) or not re.fullmatch(r"[A-Za-z0-9_-]{43}", ticket[len(ACCESS):]):
            return False
        try:
            now = int(time.time())
            digest = _hash(ticket)
            with self._open() as db:
                row = db.execute(
                    "SELECT t.expiry, b.expiry AS renewal FROM tickets t "
                    "JOIN pairing p ON p.profile=? LEFT JOIN browsers b ON t.browser=b.id "
                    "WHERE t.id=? AND t.expiry>?", (self.profile, digest, now)).fetchone()
                if not row:
                    return False
                # Avoid cutting off a long active call. A short-lived or
                # recovery login never extends. No write on ordinary requests.
                if row["renewal"] and row["expiry"] < now + 3600 and row["renewal"] > row["expiry"]:
                    db.execute("UPDATE tickets SET expiry=? WHERE id=? AND expiry>?",
                               (min(now + TICKET_TTL, row["renewal"]), digest, now))
                return True
        except (OSError, sqlite3.Error):
            return False

    @staticmethod
    def _forget(db, browser):
        db.execute("DELETE FROM tickets WHERE browser=?", (browser,))
        db.execute("DELETE FROM browsers WHERE id=?", (browser,))

    def exchange(self, request, headers):
        """Only after HTTPS Origin and the configured Tailscale owner were checked."""
        if not isinstance(request, dict):
            return _deny(400)
        action = request.get("action")
        cookie = _remembered(headers)
        if action == "unlock":
            if (set(request) != {"action", "code", "remember"}
                    or not isinstance(request["code"], str) or not request["code"].isascii()
                    or not 1 <= len(request["code"]) <= 64
                    or type(request["remember"]) is not bool):
                return _deny(400)
        elif action not in ("forget", "resume") or set(request) != {"action"}:
            return _deny(400)
        if action == "resume" and not cookie:
            return _deny()
        if not self.path.is_file():
            return _deny()
        now = int(time.time())
        try:
            with self._open(write=True) as db:
                row = db.execute("SELECT * FROM pairing WHERE profile=?", (self.profile,)).fetchone()
                if row is None:
                    return _deny()
                db.execute("DELETE FROM tickets WHERE expiry<=?", (now,))
                db.execute("DELETE FROM browsers WHERE expiry<=?", (now,))
                if action == "forget":
                    auth = headers.get("authorization", "")
                    if auth.startswith("Bearer " + ACCESS) and auth.isascii():
                        ticket = _hash(auth[7:])
                        saved = db.execute("SELECT browser FROM tickets WHERE id=?", (ticket,)).fetchone()
                        if saved and saved[0]:
                            self._forget(db, saved[0])
                        db.execute("DELETE FROM tickets WHERE id=?", (ticket,))
                    if cookie:
                        self._forget(db, _hash(cookie))
                    return 200, {"status": "ok"}, _cookie()
                if row["salt"] is None:
                    return _deny()
                if action == "resume":
                    saved = db.execute("SELECT created FROM browsers WHERE id=?", (_hash(cookie),)).fetchone()
                    if not saved:
                        return _deny()
                    return self._issue(db, now, cookie, saved["created"])
                if row["locked_until"] > now:
                    return _deny(429)
                code = request["code"].strip().replace("-", "").replace(" ", "").upper()
                if hmac.compare_digest(_hash(code), row["recovery"]):
                    # A lost phone must also lose the ability to generate new codes.
                    self._clear(db)
                    db.execute("INSERT INTO pairing(profile) VALUES (?)", (self.profile,))
                    return self._issue(db, now, "", now, rescue=True)
                step = _step(self.seed(row["salt"]), code, now, row["last_step"])
                if step is None:
                    failed = row["failures"] + 1
                    db.execute("UPDATE pairing SET failures=?, locked_until=? WHERE profile=?",
                               (failed, now + 300 if failed >= 5 else 0, self.profile))
                    return _deny(429 if failed >= 5 else 401)
                db.execute("UPDATE pairing SET last_step=?, failures=0, locked_until=0 WHERE profile=?",
                           (step, self.profile))
                if cookie:
                    self._forget(db, _hash(cookie))
                return self._issue(db, now, secrets.token_urlsafe(32) if request["remember"] else "", now)
        except (OSError, sqlite3.Error):
            return _deny(503)

    def _issue(self, db, now, cookie, created, *, rescue=False):
        expiry = min(created + MAX_AGE, now + REMEMBER)
        browser = _hash(cookie) if cookie else None
        if browser:
            db.execute("INSERT OR REPLACE INTO browsers VALUES (?,?,?)", (browser, created, expiry))
            for row in db.execute("SELECT id FROM browsers ORDER BY created DESC, rowid DESC LIMIT -1 OFFSET 8").fetchall():
                self._forget(db, row[0])
        ticket = ACCESS + secrets.token_urlsafe(32)
        ttl = RECOVERY_TTL if rescue else TICKET_TTL
        db.execute("INSERT INTO tickets VALUES (?,?,?)",
                   (_hash(ticket), browser, min(expiry, now + ttl)))
        db.execute("DELETE FROM tickets WHERE id IN (SELECT id FROM tickets ORDER BY rowid DESC LIMIT -1 OFFSET 48)")
        return (200, {"status": "ok", "access": ticket, "remembered": bool(cookie), "recovery": rescue},
                _cookie(cookie, expiry - now if cookie else 0))


def authorized(bearer, devices, value):
    if not isinstance(value, str) or not value.isascii():
        return False
    return hmac.compare_digest(value, bearer) or (devices is not None and devices.accepts(value))


async def valid_ticket(gateway, value):
    if not isinstance(value, str) or not value.isascii():
        return False
    if hmac.compare_digest(value, gateway.token):
        return True
    devices = getattr(gateway, "devices", None)
    if devices is not None and value.startswith(ACCESS):
        return await asyncio.to_thread(devices.accepts, value)
    return False


async def valid_header(gateway, headers):
    auth = headers.get("authorization", "")
    return auth.startswith("Bearer ") and await valid_ticket(gateway, auth[7:])


async def device_exchange(gateway, headers, body, writer):
    try:
        request = json.loads(body.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        return await gateway._json(writer, 400, {"error": "invalid_request"})
    code, data, extra = await asyncio.to_thread(gateway.devices.exchange, request, headers)
    await gateway._send(writer, code, json.dumps(data).encode(), extra_headers=extra)
