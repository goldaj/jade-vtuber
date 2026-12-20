"""Read the public Google results page in a dedicated browser, never a personal profile."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager, suppress
import os
from pathlib import Path
import re
import time
from urllib.parse import parse_qs, urlencode, urlsplit

from ..avatar import child_environment
from ..disclosure import contains_secret, redact_text
from .extract import Document
from .transport import public_url, ReadError

HOME = "https://www.google.com"
_HOSTS = frozenset({"www.google.com", "www.google.fr", "consent.google.com",
                    "consent.google.fr", "www.recaptcha.net", "www.gstatic.com",
                    "fonts.gstatic.com", "fonts.googleapis.com", "ssl.gstatic.com",
                    "encrypted-tbn0.gstatic.com", "encrypted-tbn1.gstatic.com",
                    "encrypted-tbn2.gstatic.com", "encrypted-tbn3.gstatic.com"})


def address(query):
    if not isinstance(query, str) or not 1 <= len(query.strip()) <= 240 or contains_secret(query):
        raise ReadError("Requête Google invalide.")
    return HOME + "/search?" + urlencode({"hl": "fr", "q": query.strip()})


class Verification(ReadError):
    def __init__(self):
        super().__init__("Google demande une vérification humaine sur le PC de Jade.")


async def _route(route):
    # The search browser cannot follow a result. Links go to the common reader.
    req = route.request
    url = urlsplit(req.url)
    if (url.scheme != "https" or url.hostname not in _HOSTS or url.port not in (443, None)
            or url.username is not None or req.resource_type in ("media", "websocket", "eventsource")):
        return await route.abort()
    await route.continue_()


@asynccontextmanager
async def search_page(profile, *, interactive=False):
    from playwright.async_api import async_playwright

    profile.mkdir(parents=True, exist_ok=True)
    env = child_environment(os.environ)
    if os.name == "nt" and Path("D:/Codex/tmp").is_dir():
        env["TEMP"] = env["TMP"] = "D:/Codex/tmp"
    async with async_playwright() as pw:
        edge = os.name == "nt" and Path(
            os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"),
            "Microsoft/Edge/Application/msedge.exe").is_file()
        context = await pw.chromium.launch_persistent_context(
            str(profile), channel="msedge" if edge else None, headless=not interactive,
            chromium_sandbox=True, accept_downloads=False, service_workers="block",
            locale="fr-FR", env=env, timeout=8000, viewport={"width": 1200, "height": 850},
            args=["--disable-background-networking", "--disable-extensions", "--disable-gpu",
                  "--no-first-run", "--renderer-process-limit=2"])
        try:
            await context.route("**/*", _route)
            await context.route_web_socket("**/*", lambda ws: ws.close())
            page = context.pages[0] if context.pages else await context.new_page()
            page.on("popup", lambda popup: asyncio.create_task(popup.close()))
            page.set_default_timeout(2500)
            yield page
        finally:
            with suppress(Exception):
                await context.close()


async def _visit(page, query, *, interactive=False):
    url = address(query)
    response = await page.goto(url, wait_until="domcontentloaded", timeout=8500)
    if response and response.status >= 400 and response.status != 429:
        raise ReadError(f"Google indisponible (HTTP {response.status}).")
    notified = declined = False
    started = time.monotonic()
    while time.monotonic() - started < (300 if interactive else 6):
        await page.wait_for_timeout(250)
        location = urlsplit(page.url)
        if location.hostname not in _HOSTS:
            raise ReadError("Page Google indisponible.")
        if location.path == "/sorry" or location.path.startswith("/sorry/") or await page.locator(
                'form#captcha-form, iframe[src*="/recaptcha/"][title*="reCAPTCHA"]').count():
            if not interactive:
                raise Verification()
            if not notified:
                print("Vérification Google attendue dans la fenêtre de Jade.", flush=True)
                notified = True
            continue
        if response and response.status == 429 and not notified:
            raise ReadError("Google limite les recherches pour le moment.")
        decline = page.get_by_role("button", name=re.compile(r"^(Tout refuser|Reject all)$", re.I)).first
        if not declined and await decline.is_visible():
            declined = True
            await decline.click()
            continue
        if (location.path == "/search" and location.hostname in ("www.google.com", "www.google.fr")
                and await page.locator("#rcnt:visible, #search:visible, #rso:visible, "
                                       "#center_col:visible, #rhs:visible").count()):
            # A converter or answer box can hydrate after the organic links.
            previous = None
            for _ in range(6):
                await page.wait_for_timeout(300)
                state = await page.evaluate("""() => [
                    document.body.innerText.length,
                    document.querySelectorAll('h3').length,
                    [...document.querySelectorAll('[aria-busy=true]')].some(e=>e.getClientRects().length)]""")
                if state == previous and not state[-1]:
                    break
                previous = state
            return
    raise ReadError("Google n’a pas affiché de résultats lisibles.")

# Visible text preserves answer boxes (converter, sports, weather, local time,
# knowledge panels...) that frequently have no h3 or external link at all.
_RESULTS = r"""() => {
    const visible = el => el && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden';
    const text = el => (el?.innerText || '').replace(/\n{3,}/g, '\n\n').trim();
    const pick = (...selectors) => selectors.map(s=>document.querySelector(s)).find(visible);
    // The featured answer and the overview can precede #center_col.
    const main = pick('#rcnt', '[role=main]', 'main', '#center_col', '#search', '#rso');
    const side = pick('#rhs');
    const top = pick('#topstuff');
    const blocks = [];
    function add(el) {
        if (!el || !text(el) || blocks.some(b => b.contains(el))) return;
        blocks.push(el);
    }
    if (top && !main?.contains(top)) add(top);
    add(main);
    add(side);
    if (!blocks.length) return null;
    const values = [], links = [], content = [];
    for (const root of blocks) {
        let visibleText = text(root);
        for (const el of root.querySelectorAll('input:not([type]),input[type=text],input[type=number],input[type=tel],select')) {
            if (!visible(el) || values.length >= 30) continue;
            const label = el.getAttribute('aria-label') || el.getAttribute('title') || '';
            const value = el.tagName === 'SELECT' ? text(el.selectedOptions[0]) : el.value;
            if (el.options?.length > 4) {
                // Chromium includes *all* choices in innerText, including
                // hundreds of unselected units/currencies in a converter.
                const list = [...el.options].map(o => o.textContent.trim()).join('\n');
                visibleText = visibleText.replace(list, value || '');
            }
            if (value && el.name !== 'q' && (el.tagName === 'SELECT' || /\d/.test(value)))
                values.push((label + ' ' + value).trim().slice(0,200));
        }
        content.push(visibleText.slice(0,160000));
        for (const link of root.querySelectorAll('a[href]')) {
            if (!visible(link) || links.length >= 100) continue;
            const heading = link.querySelector('h3') || link.closest('h3');
            const title = text(heading) || text(link) || link.getAttribute('aria-label');
            if (!title || !link.href || typeof link.href !== 'string') continue;
            let block = link;
            if (heading) {
                for (let i=0; i<7 && block.parentElement && block.parentElement!==root; i++) {
                    if (block.parentElement.querySelectorAll('h3').length > 1) break;
                    block = block.parentElement;
                    if (text(block).length > title.length + 130) break;
                }
            }
            links.push({href:link.href, label:title.slice(0,260), primary:!!heading,
                        snippet:heading ? text(block).slice(0,850) : ''});
        }
    }
    return {blocks:content, values, links};
}"""


def _target(raw):
    try:
        parts = urlsplit(raw)
        if parts.hostname in ("www.google.com", "www.google.fr", "google.com", "google.fr"):
            if parts.path == "/url":
                params = parse_qs(parts.query)
                raw = (params.get("q") or params.get("url") or [""])[0]
            elif parts.path in ("", "/", "/search", "/preferences", "/aclk"):
                return ""
        url = public_url(raw)
        if len(url) <= 2048 and urlsplit(url).hostname != "accounts.google.com":
            return url
    except (ValueError, ReadError):
        pass
    return ""


def _document(query, result):
    if not result or not any(result["blocks"]):
        raise ReadError("Google n’a pas rendu de contenu.")
    blocks = [t for t in result["blocks"] if t]
    if result["values"]:
        blocks.insert(0, "\n".join(result["values"]))
    doc = Document(address(query), "Google · " + query, "\n\n".join(blocks), kind="Google")
    seen = set()
    for item in sorted(result["links"], key=lambda x: not x["primary"]):
        url = _target(item["href"])
        if url and url not in seen:
            seen.add(url)
            doc.links.append({"label": redact_text(item["label"]), "url": url,
                              "extrait": redact_text(item["snippet"])})
    if any(len(block) >= 160_000 for block in blocks):
        doc.gaps.append("Bloc Google tronqué.")
    doc.extra["portée"] = ("Résultats affichés par Google, encadrés et extraits compris. "
                           "Les sites cités restent à ouvrir avec navigate par index.")
    return doc.clean()


class Google:
    """Optional first page. Don't reissue blocked searches or wait for a human in Live."""

    def __init__(self, directory):
        self.profile = Path(directory) / "google-public"
        self.paused = Path(directory) / "google-verification"
        self.lock = asyncio.Lock()
        self.retry_after = 0
        self._session = self._page = self._timer = None

    async def _release(self):
        if self._timer and self._timer is not asyncio.current_task():
            self._timer.cancel()
        self._timer = None
        if self._session is not None:
            session = self._session
            self._session = self._page = None
            with suppress(Exception):
                await session.__aexit__(None, None, None)

    async def _expire(self):
        await asyncio.sleep(35)
        async with self.lock:
            if self._timer is asyncio.current_task():
                await self._release()

    async def close(self):
        async with self.lock:
            await self._release()

    async def _read(self, query, interactive):
        if self._timer:
            self._timer.cancel()
            self._timer = None
        if interactive or (self._page and self._page.is_closed()):
            await self._release()
        if self._page is None:
            session = search_page(self.profile, interactive=interactive)
            self._page = await session.__aenter__()
            self._session = session
        await _visit(self._page, query, interactive=interactive)
        return _document(query, await self._page.evaluate(_RESULTS))

    async def read(self, query, *, interactive=False):
        address(query)
        async with self.lock:
            if not interactive:
                if self.paused.exists():
                    raise Verification()
                if time.monotonic() < self.retry_after:
                    raise ReadError("Google temporairement indisponible.")
            try:
                async with asyncio.timeout(330 if interactive else 13):
                    doc = await self._read(query, interactive)
            except asyncio.CancelledError:
                await self._release()
                raise
            except Verification:
                await self._release()
                self.paused.parent.mkdir(parents=True, exist_ok=True)
                self.paused.touch()
                raise
            except Exception:
                await self._release()
                self.retry_after = time.monotonic() + 120
                raise ReadError("Page de résultats Google indisponible.") from None
            if interactive:
                await self._release()
            else:
                self._timer = asyncio.create_task(self._expire(), name="jade-google-idle")
            self.paused.unlink(missing_ok=True)
            self.retry_after = 0
            return doc


def search_query(url):
    """Keep Google result links on the same path as an ordinary search."""
    parts = urlsplit(url)
    if (parts.scheme == "https" and parts.hostname in ("www.google.com", "www.google.fr",
            "google.com", "google.fr") and parts.path == "/search"):
        params = parse_qs(parts.query)
        if not {"tbm", "udm", "start"} & params.keys():
            return (params.get("q") or [""])[0].strip()
    return ""
