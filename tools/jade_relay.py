"""Small ciphertext mailbox for Jade. Linux socket activation, no AI or outbound I/O."""
from __future__ import annotations

import base64
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import time

PORT = 19843
LIMIT = 24
MAX_BODY = 7680
ID = re.compile(r"[0-9a-f]{32}\Z")
BOX = re.compile(r"[A-Za-z0-9+/]{40,7200}={0,2}\Z")


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def can_work(*, free_mib: int, available_mib: int, load: tuple, cpus: int) -> bool:
    # Do not compete with the main workloads. CPU is additionally throttled by
    # the shared low-priority slice, even if requests arrive in a burst.
    return (available_mib >= 1200 and free_mib >= 2048 and
            load[0] < cpus and load[1] < cpus * .8)


def headroom(state_dir: Path) -> bool:
    try:
        memory = Path("/proc/meminfo").read_text("ascii")
        available = next(int(v.split()[1]) for v in memory.splitlines()
                         if v.startswith("MemAvailable:"))
        return can_work(free_mib=shutil.disk_usage(state_dir).free // 2**20,
                        available_mib=available // 1024, load=os.getloadavg(),
                        cpus=len(os.sched_getaffinity(0)))
    except (OSError, ValueError, StopIteration, AttributeError):
        return False


def operate(db: sqlite3.Connection, payload: dict) -> tuple[int, dict]:
    """One writer at a time. Deleted IDs suppress retries after a lost response."""
    if type(payload) is not dict:
        return 400, {}
    op = payload.get("action")
    key = payload.get("id")
    if op != "list" and (not isinstance(key, str) or not ID.fullmatch(key)):
        return 400, {}
    if op == "list" and len(payload) == 1:
        rows = db.execute("SELECT id, box FROM notes WHERE box IS NOT NULL ORDER BY rowid DESC")
        return 200, {"notes": [{"id": uid, "box": box} for uid, box in rows]}
    if op == "remove" and len(payload) == 2:
        db.execute("UPDATE notes SET box=NULL WHERE id=?", (key,))
        db.execute("DELETE FROM notes WHERE rowid IN (SELECT rowid FROM notes "
                   "WHERE box IS NULL ORDER BY rowid DESC LIMIT -1 OFFSET ?)", (LIMIT * 4,))
        return 200, {"removed": True}
    box = payload.get("box")
    if (op != "save" or len(payload) != 3 or not isinstance(box, str)
            or not BOX.fullmatch(box)):
        return 400, {}
    try:
        base64.b64decode(box, validate=True)
    except ValueError:
        return 400, {}
    previous = db.execute("SELECT box FROM notes WHERE id=?", (key,)).fetchone()
    if previous:
        return (200, {"saved": True}) if previous[0] == box else (409, {})
    if db.execute("SELECT COUNT(box) FROM notes").fetchone()[0] >= LIMIT:
        return 409, {"full": True}
    db.execute("INSERT INTO notes VALUES(?, ?)", (key, box))
    return 200, {"saved": True}


def request(state_dir: Path, raw: bytes) -> tuple[int, dict]:
    try:
        payload = json.loads(raw)
    except (ValueError, RecursionError):
        return 400, {}
    db = sqlite3.connect(state_dir / "notes.sqlite", timeout=.25)
    try:
        with db:
            db.execute("PRAGMA max_page_count=256")
            db.execute("CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY, box TEXT)")
            db.execute("BEGIN IMMEDIATE")
            return operate(db, payload)
    finally:
        db.close()


class Handler(BaseHTTPRequestHandler):
    server_version = "Jade"
    sys_version = ""

    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def send(self, code, payload=None, *, cors=False):
        data = json.dumps(payload, separators=(",", ":")).encode() if payload is not None else b""
        self.send_response(code)
        if cors:
            self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
            self.send_header("Access-Control-Allow-Methods", "POST")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
            self.send_header("Access-Control-Max-Age", "300")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Connection", "close")
        self.end_headers()
        if data:
            self.wfile.write(data)

    def allowed(self) -> bool:
        auth = self.server.auth
        return (self.path == "/v1/notes" and
                hmac.compare_digest(digest(self.headers.get("Origin", "")), auth["origin"]) and
                hmac.compare_digest(digest(self.headers.get("Tailscale-User-Login", "").casefold()),
                                    auth["owner"]))

    def do_OPTIONS(self):
        if self.allowed():
            self.send(204, cors=True)
        else:
            self.send(403)

    def do_POST(self):
        if not self.allowed():
            return self.send(403)
        if not hmac.compare_digest(digest(self.headers.get("Authorization", "")),
                                   self.server.auth["proof"]):
            return self.send(401, cors=True)
        length = self.headers.get("Content-Length", "")
        if (self.headers.get_content_type() != "application/json" or
                "Transfer-Encoding" in self.headers or not re.fullmatch(r"[1-9]\d{0,3}", length)
                or len(self.headers.get_all("Content-Length", [])) != 1
                or int(length) > MAX_BODY):
            return self.send(400, cors=True)
        if not self.server.ready():
            return self.send(503, cors=True)
        try:
            raw = self.rfile.read(int(length))
            if len(raw) != int(length):
                return self.send(400, cors=True)
            status, data = request(self.server.state_dir, raw)
        except (sqlite3.Error, OSError):
            return self.send(503, cors=True)
        self.send(status, data, cors=True)


class Notebook(HTTPServer):
    def handle_error(self, request, client_address):
        # Never put request headers, paths or client identities in the journal.
        print("Jade notebook request interrupted", flush=True)

    def ready(self):
        return headroom(self.state_dir)


def run() -> None:
    if os.environ.get("LISTEN_PID") != str(os.getpid()) or os.environ.get("LISTEN_FDS") != "1":
        raise RuntimeError("Requires jade-notes.socket")
    os.umask(0o077)
    config = Path(os.environ["CREDENTIALS_DIRECTORY"]) / "verifiers"
    auth = json.loads(config.read_bytes())
    if not all(re.fullmatch("[0-9a-f]{64}", auth[k]) for k in ("owner", "proof", "origin")):
        raise ValueError("Invalid notebook configuration")
    with Notebook(("127.0.0.1", PORT), Handler, bind_and_activate=False) as server:
        server.socket.close()
        server.socket = socket.socket(fileno=3)
        if server.socket.getsockname() != ("127.0.0.1", PORT):
            raise RuntimeError("Unexpected notebook listener")
        server.state_dir = Path(os.environ["STATE_DIRECTORY"])
        server.auth = auth
        server.timeout = 12
        # The socket stays with systemd. Drop the interpreter and all memory
        # after a short idle period, even when the PC remains offline for days.
        while True:
            start = time.monotonic()
            server.handle_request()
            if time.monotonic() - start >= server.timeout:
                break


if __name__ == "__main__":
    run()
