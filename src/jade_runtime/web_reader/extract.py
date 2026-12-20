"""Preserve the whole readable document alongside an optional article preview."""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from urllib.parse import urljoin, urlsplit

from ..disclosure import redact_text
from .transport import public_url, ReadError, Resource

MAX_CHARS = 2_500_000
MAX_LINKS = 6000
# Ordinary side content is out of scope for a watch of the extracted text.
FRAMES = "Cadres intégrés distincts à consulter séparément."
MEDIA = "Médias ou graphique à examiner séparément."
COLLAPSED = "Certaines sections repliées peuvent manquer."
TEXT_ONLY_LIMITS = frozenset({FRAMES, MEDIA, COLLAPSED})
_JS_DATA = re.compile(
    r"\b(?:fetch|XMLHttpRequest|setTimeout|setInterval|IntersectionObserver|attachShadow"
    r"|import|createApp|createRoot|hydrateRoot|customElements\.define)\s*\(|"
    r"\b(?:window\.)?location(?:\.href\s*=|\.(?:assign|replace)\s*\(|\s*=)|"
    r"\b(?:__NEXT_DATA__|__NUXT__|__INITIAL_STATE__)\b", re.I)
_BLOCKS = frozenset("address article aside blockquote br caption dd details div dl dt fieldset "
                    "figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr li main nav ol p "
                    "pre section summary table tr ul".split())


@dataclass
class Document:
    url: str
    title: str
    text: str
    kind: str = "html"
    links: list[dict] = field(default_factory=list)
    sections: list[tuple[int, str]] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)
    preview: str = ""
    dynamic: bool = False
    extra: dict = field(default_factory=dict)

    def clean(self):
        self.title = redact_text(self.title)[:300]
        if len(self.text) > MAX_CHARS:
            self.text = self.text[:MAX_CHARS]
            self.gaps.append("Limite locale de caractères atteinte.")
        # Redaction preserves line breaks. Recompute the section offsets if
        # any character positions changed.
        clean = redact_text(self.text)
        if clean != self.text:
            starts = [0] + [m.end() for m in re.finditer("\n", clean)]
            previous = [0] + [m.end() for m in re.finditer("\n", self.text)]
            from bisect import bisect_right
            self.sections = [(starts[min(len(starts)-1, bisect_right(previous, i)-1)], name)
                             for i, name in self.sections]
            self.text = clean
        self.sections = [(i, redact_text(name)[:160]) for i, name in self.sections if i < len(self.text)]
        self.gaps = list(dict.fromkeys(self.gaps))
        self.preview = redact_text(self.preview)[:650]
        return self


def _link(base, value):
    try:
        if value and (not value.startswith("#") or value.startswith(("#/", "#!/"))):
            return public_url(urljoin(base, value))
    except (ValueError, ReadError):
        pass
    return ""


def _plain(data, headers):
    encoding = re.search("charset=([\\w-]+)", headers.get("content-type", ""), re.I)
    if encoding:
        try:
            return data.decode(encoding[1])
        except (UnicodeError, LookupError):
            pass
    try:
        return data.decode("utf-8-sig")
    except UnicodeError:
        return None


def _layout(node):
    """Emit ordered blocks once, including inline text, code and table cells."""
    from bs4 import Comment, NavigableString
    lines, sections, fragments = [], [], []
    offset = 0

    def flush():
        nonlocal offset
        line = re.sub(r"\s+", " ", "".join(fragments)).strip()
        fragments.clear()
        if line:
            lines.append(line)
            offset += len(line) + 1

    # Iterative descent also accepts very deep generated HTML.
    stack = [node]
    while stack:
        item = stack.pop()
        if item is None:
            flush()
            continue
        if isinstance(item, NavigableString):
            if not isinstance(item, Comment):
                fragments.append(str(item))
            continue
        name = item.name
        if name in _BLOCKS:
            flush()
            stack.append(None)
        if name in ("h1", "h2", "h3", "h4", "h5", "h6"):
            label = item.get_text(" ", strip=True)
            if label:
                sections.append((offset, label[:160]))
        if name == "pre":
            value = item.get_text().strip("\n")
            lines.append(value)
            offset += len(value) + 1
            continue
        if name in ("th", "td") and fragments:
            fragments.append(" | ")
        if name == "img" and item.get("alt"):
            fragments.extend((" [", item["alt"], "] "))
        if name == "a" and not item.contents and item.get("aria-label"):
            fragments.append(item["aria-label"])
        stack.extend(reversed(item.contents))
    flush()
    return "\n".join(lines), sections


def extract(resource: Resource, *, rendered=False) -> Document:
    """Return all accessible blocks. Never substitute a heuristic summary for them."""
    from bs4 import BeautifulSoup
    url, mime = resource.url, resource.mime
    plain = _plain(resource.data, resource.headers)
    if mime in ("text/plain", "text/csv", "text/markdown", "text/x-markdown",
                "application/json", "application/xml", "text/xml", "application/rss+xml",
                "application/atom+xml") or mime.endswith("+json"):
        text = plain if plain is not None else resource.data.decode("utf-8", "replace")
        return Document(url, url.rsplit("/", 1)[-1] or url, text.replace("\r\n", "\n"),
                        kind="texte", gaps=[] if plain is not None else ["Encodage incertain."]).clean()
    if mime not in ("text/html", "application/xhtml+xml", ""):
        raise ReadError("Type de document non pris en charge.")
    soup = BeautifulSoup(plain if plain is not None else resource.data, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    scripts = [] if rendered else soup.find_all("script")
    reactive = not rendered and (
        urlsplit(url).fragment or soup.find("meta", attrs={"http-equiv": re.compile("^refresh$", re.I)})
        or soup.find("iframe")
        or any(tag.get("type") == "module" or tag.get("id") == "__NEXT_DATA__"
               or _JS_DATA.search(str(tag.string or "")[:200_000]) for tag in scripts))
    bundles = any(tag.get("src") for tag in scripts)
    base = _link(url, soup.base.get("href")) if soup.base else ""
    # libxml can put article markup inside <head> if the body tag was omitted.
    # html.parser preserves those HTML fragments instead of dropping the page.
    if soup.body is None:
        soup = BeautifulSoup(plain if plain is not None else resource.data, "html.parser")
    for tag in soup.find_all(["script", "style", "noscript", "template", "title"]):
        tag.decompose()
    body = soup.body or soup
    text, sections = _layout(body)
    doc = Document(url, title or url, text, "navigateur" if rendered else "html", sections=sections)
    seen = set()
    for tag in body.find_all(["a", "iframe", "area"]):
        link = _link(base or url, tag.get("href") or tag.get("src"))
        if not link or link in seen:
            continue
        if len(doc.links) >= MAX_LINKS:
            doc.gaps.append("Liste de liens limitée.")
            break
        seen.add(link)
        name = tag.get_text(" ", strip=True) or tag.get("aria-label") or tag.get("title") or link
        doc.links.append({"label": redact_text(name)[:150], "url": link})
    if body.find("iframe"):
        doc.gaps.append(FRAMES)
    if body.find(["canvas", "video", "audio"]):
        doc.gaps.append(MEDIA)
    if re.search(r"captcha|just a moment\W*$|access denied|vérification de sécurité",
                 title + "\n" + text[:220], re.I):
        doc.gaps.append("Possible contrôle d'accès du site.")
    placeholder = re.search(r"(?:enable|activer|activez) javascript|loading[.…]|chargement[.…]", text, re.I)
    # A perfectly readable navigation bar or server-side preview can be much
    # longer than the actual content that is loaded later.
    doc.dynamic = bool(not rendered and (not text or reactive or placeholder or
        (bundles and (not body.find("article") or body.select_one(
            "#app, #root, #__next, [data-reactroot], [aria-live], [data-src]"))) or
        (scripts and (len(text) < 100 or body.select_one(
            'button, [role="tab"], [aria-busy="true"], [aria-expanded="false"]')))))
    if body.find(attrs={"aria-expanded": "false", "aria-controls": True}):
        doc.gaps.append(COLLAPSED)
    if body.find(attrs={"aria-rowcount": "-1"}) or body.find(attrs={"aria-setsize": "-1"}):
        doc.gaps.append("Liste de taille inconnue, éléments hors écran possiblement absents.")
    if rendered and (not text or placeholder and len(text) < 300):
        doc.gaps.append("Chargement incomplet.")
    if len(resource.data) < 1_500_000 and len(text) > 1600:
        # Only the preview may omit navigation and boilerplate.
        try:
            import trafilatura
            article = trafilatura.extract(plain or resource.data, favor_recall=True,
                                           include_tables=True, fast=True)
            doc.preview = redact_text(article or "")[:650]
        except (ValueError, TypeError, RecursionError, UnicodeError):
            pass
    return doc.clean()
