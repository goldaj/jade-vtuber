"""Lazy, serial Chromium renderer. Only the local HTTP reader performs network I/O."""
from __future__ import annotations

import asyncio
from contextlib import suppress
from dataclasses import dataclass
import os
from pathlib import Path
from urllib.parse import urlsplit

from ..avatar import child_environment
from .browser_dom import SNAPSHOT, STEP
from .extract import Document, FRAMES, MAX_LINKS, extract
from .transport import fetch, public_url, ReadError, Resource


@dataclass
class View:
    document: Document
    png: bytes | None = None


class Browser:
    def __init__(self, fetcher=fetch, *, idle=35):
        self.fetch = fetcher
        self.idle = idle
        self.lock = asyncio.Lock()
        self._engine = self._browser = self._timer = None

    async def _start(self):
        if self._browser and self._browser.is_connected():
            return self._browser
        await self._stop()
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise ReadError("Playwright absent du PC.") from exc
        if os.name == "nt" and Path("D:/Codex/caches/playwright").is_dir():
            os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "D:/Codex/caches/playwright")
        self._engine = await async_playwright().start()
        env = child_environment(os.environ)
        if os.name == "nt" and Path("D:/Codex/tmp").is_dir():
            env["TEMP"] = env["TMP"] = "D:/Codex/tmp"
        # External traffic must be handled by route.fulfill, including JS requests.
        self._browser = await self._engine.chromium.launch(
            headless=True, chromium_sandbox=True, env=env, timeout=8000,
            args=["--host-resolver-rules=MAP * ~NOTFOUND", "--disable-background-networking",
                  "--force-webrtc-ip-handling-policy=disable_non_proxied_udp", "--disable-extensions",
                  "--disable-gpu", "--renderer-process-limit=2"])
        return self._browser

    async def _stop(self):
        if self._browser:
            with suppress(Exception):
                await self._browser.close()
            self._browser = None
        if self._engine:
            with suppress(Exception):
                await self._engine.stop()
            self._engine = None

    def _cancel_timer(self):
        if self._timer and self._timer is not asyncio.current_task():
            self._timer.cancel()
        self._timer = None

    async def close(self):
        self._cancel_timer()
        async with self.lock:
            self._cancel_timer()
            await self._stop()

    async def _expire(self):
        await asyncio.sleep(self.idle)
        async with self.lock:
            if self._timer is asyncio.current_task():
                self._timer = None
                await self._stop()

    async def render(self, resource: Resource, *, capture=False, scroll=0, expand=False, index=0):
        async with self.lock:
            self._cancel_timer()
            try:
                async with asyncio.timeout(19):
                    browser = await self._start()
                    context = await browser.new_context(
                        accept_downloads=False, service_workers="block", locale="fr-FR",
                        viewport={"width": 1180, "height": 780}, java_script_enabled=True)
                    try:
                        return await self._visit(context, resource, capture, scroll, expand, index)
                    finally:
                        await context.close()
            except ReadError:
                raise
            except Exception as exc:
                raise ReadError("Le navigateur n’a pas pu terminer le rendu.") from exc
            finally:
                if self._engine:
                    self._timer = asyncio.create_task(self._expire(), name="jade-web-idle")

    async def _visit(self, context, resource, capture, scroll, expand, index):
        page = await context.new_page()
        page.set_default_timeout(1600)
        gaps, pending = set(), set()
        navigations = 0
        requests, remaining = 0, 20 * 1024 * 1024
        slots = asyncio.Semaphore(3)

        failures = []

        async def route_read(route):
            nonlocal navigations, requests, remaining
            req = route.request
            kind = req.resource_type
            if (req.method != "GET" or kind in ("media", "eventsource", "websocket")
                    or (not capture and kind in ("image", "font"))):
                if kind in ("xhr", "fetch", "document", "eventsource"):
                    gaps.add("Certaines requêtes interactives sont hors lecture seule.")
                return await route.abort()
            main = False
            try:
                main = kind == "document" and req.frame == page.main_frame
                url = public_url(req.url)
                if main:
                    navigations += 1
                    if navigations > 5:
                        raise ReadError("Trop de redirections du navigateur.")
                if main and navigations == 1 and url == resource.url.partition("#")[0]:
                    result = resource
                else:
                    if requests >= 75 or remaining <= 0:
                        raise ReadError("Limite de ressources du navigateur.")
                    requests += 1
                    async with slots:
                        # Only the new context's first-party site state is
                        # eligible. The personal browser is never consulted.
                        headers = req.headers
                        first_party = urlsplit(url)[:2] == urlsplit(resource.url)[:2]
                        cookie = await req.header_value("cookie") if first_party else None
                        result = await asyncio.to_thread(
                            self.fetch, url, timeout=5.0, limit=min(remaining, 4_000_000),
                            accept=headers.get("accept", "*/*"), browser_cookie=cookie,
                            origin=headers.get("origin"))
                        remaining -= len(result.data)
                        if remaining < 0:
                            raise ReadError("Limite de ressources du navigateur.")
                        if urlsplit(result.url)[:2] != urlsplit(url)[:2]:
                            # Do not execute a different site's document or
                            # scripts in the original origin.
                            raise ReadError("Lien redirigé vers un autre site à consulter séparément.")
                headers = {"content-type": result.mime, **result.headers}
                if result.mime.startswith("text/") and "charset" not in headers["content-type"].lower():
                    with suppress(UnicodeDecodeError):
                        result.data.decode("utf-8")
                        headers["content-type"] = result.mime + "; charset=utf-8"
                await route.fulfill(status=result.status, body=result.data, headers=headers)
            except Exception as exc:
                if main:
                    failures.append(exc if isinstance(exc, ReadError) else
                                    ReadError("La navigation du site a échoué."))
                elif kind in ("xhr", "fetch", "script", "document"):
                    gaps.add("Certaines ressources dynamiques sont inaccessibles.")
                with suppress(Exception):
                    await route.abort()

        await context.route("**/*", route_read)
        await context.route_web_socket("**/*", lambda ws: ws.close())
        page.on("popup", lambda popup: asyncio.create_task(popup.close()))
        page.on("request", lambda r: pending.add(r) if r.resource_type in
                ("xhr", "fetch", "script", "document") else None)
        page.on("requestfinished", pending.discard)
        page.on("requestfailed", pending.discard)
        # A script can navigate before DOMContentLoaded. Follow the main
        # frame through the transition instead of sampling a redirect page.
        await page.goto(resource.url, wait_until="commit", timeout=8000)
        rows = await _settle(page, pending, gaps, expand, failures)
        if failures:
            raise failures[0]
        if not navigations:
            raise ReadError("Document absent du navigateur.")
        url = public_url(page.url)
        html = await page.evaluate(SNAPSHOT)
        if html is None:
            raise ReadError("Page trop volumineuse pour le navigateur.")
        doc = await asyncio.to_thread(extract, Resource(url, html.encode()), rendered=True)
        if rows:
            await asyncio.to_thread(_include_rows, doc, rows)
        if len(page.frames) > 1:
            await _frames(page, doc, 10_000_000 - len(html), gaps)
        doc.gaps.extend(sorted(gaps))
        png = None
        if capture:
            from .visual import observe
            doc.extra["visuel"], png = await observe(page, scroll, index)
        return View(doc, png)


async def _settle(page, pending, gaps, expand, failures):
    """Wait for useful document stability, with a deadline even for live feeds."""
    from playwright.async_api import Error

    start = asyncio.get_running_loop().time()
    previous = current = None
    opened, rows = set(), {}
    stable = clicks = 0
    for _ in range(38):
        await page.wait_for_timeout(200)
        if failures:
            raise failures[0]
        if current != page.url:
            current = page.url
            previous = None
            stable = clicks = 0
            opened.clear()
            rows.clear()
        try:
            state = await page.evaluate(STEP, {
                "expand": expand and clicks < 12, "opened": list(opened),
                "advance": not pending and stable == 0})
        except Error as exc:
            if "execution context was destroyed" in str(exc).casefold() or "navigation" in str(exc).lower():
                continue
            raise
        if not state:
            continue
        if state["openedId"]:
            opened.add(state["openedId"])
        if state["clicked"]:
            clicks += 1
        for line in state["rows"]:
            if len(rows) < 1200:
                rows[line] = None
            else:
                gaps.add("Limite de lignes défilantes atteinte.")
                break
        signature = state["signature"]
        settled = (signature == previous and signature[-1] != "loading" and state["atEnd"]
                   and not state["busy"] and not state["clicked"] and not pending)
        stable = stable + 1 if settled else 0
        previous = signature
        if stable >= 3 and asyncio.get_running_loop().time() - start >= 2.4:
            break
    else:
        gaps.add("Défilement ou chargement non terminé.")
    if clicks >= 12:
        gaps.add("Limite de dépliage des sections atteinte.")
    if pending:
        gaps.add("Des requêtes de contenu restent en cours.")
    return rows


def _include_rows(doc, rows):
    """Recover rows already removed by a virtual list without duplicating the final view."""
    visible = " ".join(doc.text.split())
    missing = [line for line in rows if line not in visible]
    if missing:
        label = "Éléments lus pendant le défilement"
        doc.sections.append((len(doc.text) + 1, label))
        doc.text += "\n" + label + "\n" + "\n".join(missing)
        doc.extra["lignes_supplémentaires"] = len(missing)
        doc.clean()


async def _frames(page, doc, remaining, gaps):
    """Read accessible child documents under their own URL and link base."""
    from playwright.async_api import Error

    children = page.frames[1:]
    count = 0
    known = {link["url"] for link in doc.links}
    for frame in children[:5]:
        try:
            element = await frame.frame_element()
            if not await element.is_visible():
                continue
            url = doc.url if frame.url == "about:srcdoc" else public_url(frame.url)
            html = await frame.evaluate(SNAPSHOT)
            if not html or len(html) > remaining:
                gaps.add("Un cadre intégré dépasse la taille disponible.")
                continue
            remaining -= len(html)
            child = await asyncio.to_thread(extract, Resource(url, html.encode()), rendered=True)
        except (Error, ReadError):
            gaps.add("Un cadre intégré reste inaccessible.")
            continue
        if not child.text:
            continue
        label = "Cadre intégré · " + child.title
        doc.sections.append((len(doc.text) + 1, label))
        doc.text += "\n" + label + "\n" + url + "\n"
        doc.sections.extend((len(doc.text) + pos, name) for pos, name in child.sections)
        doc.text += child.text
        for link in child.links:
            if link["url"] not in known and len(doc.links) < MAX_LINKS:
                known.add(link["url"])
                doc.links.append(link)
        doc.gaps.extend(child.gaps)
        count += 1
    if count:
        doc.extra["cadres_lus"] = count
        if count == len(children) and FRAMES in doc.gaps:
            doc.gaps.remove(FRAMES)
        doc.clean()
