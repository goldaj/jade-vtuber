"""Lazy, serial Chromium renderer. Only the local HTTP reader performs network I/O."""
from __future__ import annotations

import asyncio
from contextlib import suppress
from dataclasses import dataclass
import os
from pathlib import Path
import re

from ..avatar import child_environment
from .extract import Document, extract
from .transport import fetch, public_url, ReadError, Resource

_MORE = re.compile(r"^(?:(?:voir|afficher|lire|charger|montrer) (?:plus|la suite|davantage)|"
                   r"(?:read|show|load|view) more|expand all|tout déplier|"
                   r"plus de (?:commentaires|résultats)|more (?:comments|results))\s*[…\.›»]*$", re.I)
_LIMIT = 14
_SNAPSHOT = """() => {
    const copy = document.documentElement.cloneNode(true);
    function walk(original, target) {
        const children = [...original.querySelectorAll("*")];
        const clones = [...target.querySelectorAll("*")];
        children.forEach((element, index) => {
            if (element.shadowRoot && clones[index]) {
                const section = document.createElement('section');
                section.innerHTML = element.shadowRoot.innerHTML;
                walk(element.shadowRoot, section);
                clones[index].append(section);
            }
        });
    }
    walk(document.documentElement, copy);
    copy.querySelectorAll("script,style,noscript,template,[hidden]").forEach(el => el.remove());
    return copy.outerHTML;
}"""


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

    async def render(self, resource: Resource, *, capture=False, scroll=0, expand=False):
        async with self.lock:
            self._cancel_timer()
            try:
                async with asyncio.timeout(19):
                    browser = await self._start()
                    context = await browser.new_context(
                        accept_downloads=False, service_workers="block", locale="fr-FR",
                        viewport={"width": 1180, "height": 780}, java_script_enabled=True)
                    try:
                        return await self._visit(context, resource, capture, scroll, expand)
                    finally:
                        await context.close()
            except ReadError:
                raise
            except Exception as exc:
                raise ReadError("Le navigateur n’a pas pu terminer le rendu.") from exc
            finally:
                if self._engine:
                    self._timer = asyncio.create_task(self._expire(), name="jade-web-idle")

    async def _visit(self, context, resource, capture, scroll, expand):
        page = await context.new_page()
        page.set_default_timeout(1600)
        gaps, pending = set(), set()
        loaded = False
        requests, remaining = 0, 20 * 1024 * 1024
        slots = asyncio.Semaphore(3)

        async def route_read(route):
            nonlocal loaded, requests, remaining
            req = route.request
            kind = req.resource_type
            if (req.method != "GET" or kind in ("media", "eventsource", "websocket")
                    or (not capture and kind in ("image", "font"))):
                if kind in ("xhr", "fetch") and req.method != "GET":
                    gaps.add("Certaines requêtes interactives sont hors lecture seule.")
                return await route.abort()
            try:
                url = public_url(req.url)
                if kind == "document":
                    if loaded or url != resource.url or req.frame != page.main_frame:
                        gaps.add("Navigation supplémentaire à consulter séparément.")
                        return await route.abort()
                    loaded = True
                    result = resource
                else:
                    if requests >= 75 or remaining <= 0:
                        gaps.add("Limite de ressources du navigateur.")
                        return await route.abort()
                    requests += 1
                    async with slots:
                        result = await asyncio.to_thread(self.fetch, url, timeout=5.0,
                                                         limit=min(remaining, 4_000_000))
                        remaining -= len(result.data)
                        if remaining < 0:
                            raise ReadError("Limite de ressources du navigateur.")
                headers = {"content-type": result.mime, **result.headers}
                if result.mime.startswith("text/") and "charset" not in headers["content-type"].lower():
                    with suppress(UnicodeDecodeError):
                        result.data.decode("utf-8")
                        headers["content-type"] = result.mime + "; charset=utf-8"
                await route.fulfill(status=result.status, body=result.data, headers=headers)
            except Exception:
                if kind in ("xhr", "fetch", "script", "document"):
                    gaps.add("Certaines ressources dynamiques sont inaccessibles.")
                with suppress(Exception):
                    await route.abort()

        await context.route("**/*", route_read)
        await context.route_web_socket("**/*", lambda ws: ws.close())
        page.on("popup", lambda popup: asyncio.create_task(popup.close()))
        page.on("request", lambda r: pending.add(r) if r.resource_type in ("xhr", "fetch") else None)
        page.on("requestfinished", pending.discard)
        page.on("requestfailed", pending.discard)
        await page.goto(resource.url, wait_until="domcontentloaded", timeout=9500)
        await page.wait_for_timeout(380)
        try:
            await page.wait_for_function(
                "() => document.body && document.body.innerText.trim().length > 32",
                timeout=1500)
        except Exception:
            pass
        if not loaded:
            raise ReadError("Document absent du navigateur.")
        initial_url = page.url
        previous = None
        stable = 0
        for _ in range(_LIMIT):
            await page.evaluate("""() => {
                for (const d of document.querySelectorAll("details")) d.open = true;
                window.scrollBy(0, Math.max(innerHeight * 1.5, document.body.scrollHeight / 7));
            }""")
            if expand:
                button = page.get_by_role("button", name=_MORE).first
                if await button.count() and await button.is_visible() and await button.is_enabled():
                    try:
                        await button.click(timeout=650)
                    except Exception:
                        gaps.add("Un bouton de lecture n’a pas pu être ouvert.")
                        expand = False
            await page.wait_for_timeout(180)
            size = await page.evaluate("""() => [document.body.innerText.length,
                document.documentElement.scrollHeight, Math.ceil(scrollY + innerHeight)]""")
            stable = stable + 1 if size == previous and size[2] >= size[1]-2 and not pending else 0
            previous = size
            if stable >= 2:
                break
        else:
            gaps.add("Défilement ou chargement non terminé.")
        if page.url != initial_url:
            gaps.add("La navigation a changé pendant le rendu.")
        if pending:
            gaps.add("Des requêtes de contenu restent en cours.")
        html = await page.evaluate(_SNAPSHOT)
        if len(html) > 10_000_000:
            raise ReadError("Page trop volumineuse pour le navigateur.")
        doc = await asyncio.to_thread(extract, Resource(resource.url, html.encode()), rendered=True)
        doc.gaps.extend(sorted(gaps))
        if not expand and await page.get_by_role("button", name=_MORE).count():
            doc.gaps.append("Contenu dépliable disponible via le rendu étendu.")
        png = None
        if capture:
            await page.evaluate("y => window.scrollTo(0, y)", scroll)
            await page.wait_for_timeout(300)
            doc.extra["scroll"] = await page.evaluate("() => [scrollY, document.body.scrollHeight]")
            png = await page.screenshot(type="png", animations="disabled", timeout=2200)
        return View(doc, png)
