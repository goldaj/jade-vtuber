"""SearXNG on this computer. No shared public instance or paid fallback."""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

import requests

from ..avatar import child_environment
from ..disclosure import redact_text
from ..web_reader.transport import public_url, ReadError
from ..web_search import SearchHit, SearchResponse

WSL_ROOT = "/mnt/d/Codex/tools/jade-searxng"
REVISION = "d32e8c0b9d3457cb8fac222ab7696fe0dd1a7504"


def _argv():
    if os.name != "nt":
        raise RuntimeError("configure the local SearXNG URL")
    root = WSL_ROOT
    source = f"{root}/searxng-{REVISION}"
    worker = Path(__file__).with_name("searx_worker.py").resolve()
    # Fixed command. The only request data is JSON written to stdin.
    argv = ["wsl.exe", "-d", "Ubuntu", "--cd", "/", "--exec", "nice", "-n", "16",
            "env", "-i", "PATH=/usr/bin:/bin", "LANG=C.UTF-8",
            f"HOME={root}/user", f"TMPDIR={root}/user", f"PYTHONPATH={source}:{root}/lib",
            "PYTHONPYCACHEPREFIX=/mnt/d/Codex/caches/searxng-py312",
            f"SEARXNG_SETTINGS_PATH={root}/settings.yml",
            f"{root}/interpreters/cpython-3.12-linux-x86_64-gnu/bin/python3",
            f"/mnt/{worker.drive[0].lower()}{worker.as_posix()[2:]}"]
    return argv


class SearxngProvider:
    name = "searxng"

    def __init__(self, base: str):
        self.base = base.rstrip("/")
        self._worker = None
        self._idle = None
        self._lock = asyncio.Lock()
        if self.base != "wsl":
            site = urlsplit(self.base)
            if (site.scheme not in ("http", "https") or site.hostname not in ("127.0.0.1", "::1", "localhost")
                    or site.username is not None or site.query or site.fragment or site.path):
                raise ValueError("JADE_SEARXNG_URL requires the local service origin or wsl")

    async def _stop(self):
        if self._idle:
            if self._idle is not asyncio.current_task():
                self._idle.cancel()
            self._idle = None
        worker, self._worker = self._worker, None
        if worker and worker.returncode is None:
            worker.stdin.close()
            try:
                await asyncio.wait_for(worker.wait(), 1.5)
            except TimeoutError:
                if worker.returncode is None:
                    worker.kill()
                await worker.wait()

    async def _expire(self):
        await asyncio.sleep(90)
        async with self._lock:
            if self._idle is asyncio.current_task():
                await self._stop()

    async def close(self):
        async with self._lock:
            await self._stop()

    async def _request(self, query):
        async with self._lock:
            if self._idle:
                self._idle.cancel()
                self._idle = None
            if self._worker is None or self._worker.returncode is not None:
                self._worker = await asyncio.create_subprocess_exec(
                    *_argv(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL, env=child_environment(os.environ),
                    creationflags=subprocess.CREATE_NO_WINDOW, limit=1_000_000)
            try:
                self._worker.stdin.write(json.dumps({"q": query}).encode() + b"\n")
                await self._worker.stdin.drain()
                data = json.loads(await self._worker.stdout.readline())
                self._idle = asyncio.create_task(self._expire(), name="jade-searx-idle")
                return data
            except BaseException:
                await self._stop()
                raise

    def _http(self, query, timeout):
        with requests.Session() as session:
            session.trust_env = False
            response = session.get(self.base + "/search",
                                   params={"q": query, "format": "json", "language": "fr"},
                                   timeout=timeout, allow_redirects=False)
            if response.status_code != 200:
                raise RuntimeError("local metasearch unavailable")
            return response.json()

    async def search(self, query, *, max_results, timeout):
        async with asyncio.timeout(timeout):
            if self.base == "wsl":
                data = await self._request(query)
            else:
                data = await asyncio.to_thread(self._http, query, timeout)
        hits = {}
        for record in data["results"]:
            if not isinstance(record, dict):
                continue
            try:
                url = public_url(record.get("url") or "")
            except ReadError:
                continue
            if len(url) > 2048:
                continue
            hits.setdefault(url, SearchHit(
                title=redact_text(str(record.get("title") or ""))[:300],
                content=redact_text(str(record.get("content") or ""))[:5000],
                url=url, published_date=str(record.get("publishedDate") or "")[:100] or None))
            if len(hits) >= max_results:
                break
        if not hits and data.get("unresponsive_engines"):
            raise RuntimeError("local metasearch returned no usable source")
        return SearchResponse(tuple(hits.values()), credits=0)
