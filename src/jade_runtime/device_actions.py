"""Owner actions on fixed Jade folders and short-lived links on the active phone."""
import asyncio
from collections import deque
import os
from pathlib import Path
import re
import secrets
import shutil
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = {"pc_project": ROOT, "pc_docs": ROOT / "docs"}


def _open_folder(path):
    if not hasattr(os, "startfile") or not path.is_dir() or path.resolve() != path:
        return "indisponible"
    os.startfile(str(path), "open")
    # Windows does not report whether Explorer became visible to the user.
    return "transmis_windows"


def _resources():
    result = {"pc_open": hasattr(os, "startfile"), "logical_cpus": os.cpu_count()}
    try:
        result["project_disk_free_gib"] = round(shutil.disk_usage(ROOT).free / 2**30, 1)
        if os.name == "nt":
            import ctypes as c

            class Memory(c.Structure):
                _fields_ = [("length", c.c_uint32), ("load", c.c_uint32),
                            ("total", c.c_uint64), ("available", c.c_uint64),
                            ("other", c.c_uint64 * 5)]

            memory = Memory()
            memory.length = c.sizeof(memory)
            if c.windll.kernel32.GlobalMemoryStatusEx(c.byref(memory)):
                result.update(available_ram_gib=round(memory.available / 2**30, 1),
                              total_ram_gib=round(memory.total / 2**30, 1))
    except OSError:
        pass
    return result


def _playlist(value):
    if value.startswith("https://"):
        url = urlsplit(value)
        if url.netloc not in ("www.youtube.com", "youtube.com", "music.youtube.com", "m.youtube.com") or (
                url.path not in ("/playlist", "/watch")):
            raise ValueError
        [value] = parse_qs(url.query).get("list", [])
    if not re.fullmatch(r"[a-zA-Z0-9_-]{10,90}", value):
        raise ValueError
    return value


class DeviceActions:
    def __init__(self, phone, *, clock, opener=_open_folder):
        self.phone, self.clock, self.opener = phone, clock, opener
        self._pending = None
        self._recent = deque(maxlen=32)

    def _expire(self):
        if self._pending and self.clock() >= self._pending[0]["at"] + 90:
            self._pending[0]["status"] = "expiré"
            self._pending = None

    def offer(self, thread):
        self._expire()
        if not self._pending or self._pending[1] != thread:
            return None
        record, _, ticket = self._pending
        return {**ticket, "expires_in": max(0, int(record["at"] + 90 - self.clock()))}

    def report(self, thread, data):
        if not isinstance(data, dict) or set(data) != {"id", "status"} or data["status"] not in (
                "displayed", "selected", "dismissed"):
            raise ValueError
        ticket = self.offer(thread)
        if not ticket or ticket["id"] != data["id"]:
            return False
        state = data["status"]
        self._pending[0]["status"] = {"displayed": "affiché", "selected": "touché",
                                      "dismissed": "écarté"}[state]
        if state != "displayed":
            self._pending = None
        return True

    async def status(self):
        resources = await asyncio.wait_for(asyncio.to_thread(_resources), 2)
        self._expire()
        return {"status": "ok", **resources, "recent": list(self._recent)[:4],
                "limite": "Un lien touché ne prouve ni lecture ni navigation. RAM disponible à cet instant."}

    async def request(self, incoming, target, value):
        self._expire()
        value = value.strip()
        if target in FOLDERS:
            if value:
                raise ValueError
        elif target == "route":
            if not 2 <= len(value) <= 165 or not value.isprintable():
                raise ValueError
        elif target == "playlist":
            value = _playlist(value)
        else:
            raise ValueError
        record = {"target": target, "at": self.clock()}
        if target in FOLDERS:
            self._recent.appendleft(record)
            record["status"] = "en_cours"
            try:
                record["status"] = await asyncio.wait_for(
                    asyncio.to_thread(self.opener, FOLDERS[target]), 3)
            except TimeoutError:
                record["status"] = "inconnu"
            except (OSError, NotImplementedError):
                record["status"] = "échec"
        else:
            thread, error = self.phone.choose_thread(incoming)
            if error:
                return {"status": error}
            if self._pending:
                return {"status": "proposition_déjà_en_attente"}
            record["status"] = "proposé"
            self._recent.appendleft(record)
            self._pending = (record, thread, {"id": secrets.token_hex(16), "kind": target, "value": value})
        return dict(record)
