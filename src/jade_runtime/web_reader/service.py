"""One reader per host and a capability bound to the current conversation."""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
import re
import time
from uuid import uuid4

from ..disclosure import redact_data
from .browser import Browser
from .extract import Document, extract
from .study import compare, study
from .store import scope_for, Store
from .tools import decode
from .watch import Watches, watch_scope
from .transport import fetch, public_url, ReadError

LOG = logging.getLogger("jade.web.reader")


class Reader:
    def __init__(self, path: Path, *, fetcher=fetch, journal=None, timeout=10.0):
        self.store = Store(path)
        self.fetch = fetcher
        self.browser = Browser(fetcher)
        self.google = None
        self.journal = journal
        self.timeout = timeout
        self.watches = Watches(self.store, self.load)
        self.slots = asyncio.Semaphore(2)

    async def close(self):
        await self.watches.close()
        if self.google is not None:
            await self.google.close()
        await self.browser.close()

    async def load(self, url, mode="auto"):
        async with self.slots:
            url = public_url(url)
            resource = await asyncio.to_thread(self.fetch, url, timeout=self.timeout)
            if resource.mime == "application/pdf" or b"%PDF-" in resource.data[:24]:
                from .pdf import extract_pdf
                return await asyncio.to_thread(extract_pdf, resource)
            if len(resource.data) > 5_000_000 and resource.mime in ("", "text/html", "application/xhtml+xml"):
                raise ReadError("Page HTML trop lourde pour le lecteur local.")
            doc = await asyncio.to_thread(extract, resource)
            if doc.kind == "html" and (mode == "navigateur" or doc.dynamic):
                try:
                    view = await self.browser.render(resource, expand=True)
                    if view.document.text:
                        return view.document
                    raise ReadError("Le navigateur n’a pas rendu de contenu.")
                except ReadError as exc:
                    if doc.dynamic and (len(doc.text) < 100 or not doc.text.strip()):
                        raise
                    doc.gaps.append(str(exc))
                    doc.extra["rendu"] = "Texte HTML initial uniquement. Données dynamiques non confirmées."
            if not doc.text:
                raise ReadError("Aucun texte lisible sur cette page.")
            return doc

    async def open(self, scope, url, mode="auto"):
        url = public_url(url)
        if self.google is not None:
            from .google import search_query
            if query := search_query(url):
                return await self.google_page(scope, query), False
        if mode == "auto":
            hit = await asyncio.to_thread(self.store.get, scope, url=url)
            if hit and not hit.doc.dynamic and "rendu" not in hit.doc.extra:
                return hit, True
        doc = await self.load(url, mode)
        return await asyncio.to_thread(self.store.put, scope, doc), False

    async def google_page(self, scope, query):
        doc = await self.google.read(query)
        return await asyncio.to_thread(self.store.put, scope, doc)

    async def first(self, scope, entry, cached=False):
        result = await asyncio.to_thread(self.store.read, scope, entry, 0)
        if result["next_offset"] and entry.doc.preview:
            result["aperçu_article"] = entry.doc.preview
        return {**result, "cache": cached}

    async def run(self, scope, op, args, *, review=None, watcher=None):
        if op == "watch":
            if not watcher:
                raise ReadError("La veille se gère depuis une conversation Jade.")
            return await self.watches.manage(watcher, scope, **args)
        if op == "repository":
            from .github import repository
            async with self.slots:
                doc = await asyncio.to_thread(repository, self.fetch, **args)
            entry = await asyncio.to_thread(self.store.put, scope, doc)
            return await self.first(scope, entry)
        if op == "open":
            entry, cached = await self.open(scope, args["url"], args["mode"])
            return await self.first(scope, entry, cached)
        if op == "revisit":
            return {"pages": await asyncio.to_thread(self.store.recent, scope)}
        if op == "compare":
            refs = list(dict.fromkeys(r.strip() for r in args["refs"].split(",") if r.strip()))
            if not 2 <= len(refs) <= 4:
                raise ReadError("Précise deux à quatre références de pages.")
            entries = [await asyncio.to_thread(self.store.get, scope, ref) for ref in refs]
            return await asyncio.to_thread(compare, entries, args["query"])
        entry = await asyncio.to_thread(self.store.get, scope, args["ref"])
        offset = args.get("offset", 0)
        if op == "capture":
            from .visual import describe
            if entry.doc.kind not in ("html", "navigateur", "visuel"):
                raise ReadError("La capture s’applique aux pages Web.")
            async with self.slots:
                resource = await asyncio.to_thread(self.fetch, entry.doc.url, timeout=self.timeout)
                view = await self.browser.render(resource, capture=True, scroll=args["scroll"],
                                                 index=args["index"], expand=True)
            data = view.document.extra["visuel"]
            ocr = await describe(view.png)
            visual = Document(view.document.url, view.document.title, ocr + "\n" +
                              json.dumps(data, ensure_ascii=False), kind="visuel",
                              extra={"source": entry.ref, "numéro": args["index"]},
                              gaps=view.document.gaps.copy()).clean()
            analysis = await asyncio.to_thread(self.store.put, scope, visual)
            return await self.first(scope, analysis)
        if op == "review":
            return await study(self.store, entry, args["question"], review)
        if op == "outline":
            sections = entry.doc.sections
            end = min(offset+30, len(sections))
            return {**entry.info(), "titres": sections[offset:end],
                    "next_offset": end if end < len(sections) else None}
        if op == "read":
            return await asyncio.to_thread(self.store.read, scope, entry, offset)
        if op == "find":
            return await asyncio.to_thread(find, entry, args["query"], offset)
        if op == "links":
            links = entry.doc.links
            end = min(offset+16, len(links))
            return {**entry.info(), "items": [{"index": i, **links[i]} for i in range(offset, end)],
                    "next_offset": end if end < len(links) else None}
        if op == "navigate":
            index = args["index"]
            if index >= len(entry.doc.links):
                raise ReadError("Lien inconnu.")
            target, cached = await self.open(scope, entry.doc.links[index]["url"])
            return await self.first(scope, target, cached)
        raise ReadError("Opération de lecture inconnue.")

    async def _record(self, audit, status, **fields):
        if self.journal is None or not audit:
            return
        try:
            await asyncio.to_thread(self.journal.append, {
                **audit, **fields, "status": status, "timestamp": time.time()})
        except OSError as exc:
            LOG.warning("Web reader journal unavailable (%s)", type(exc).__name__)

    async def execute(self, scope, name, raw, *, call_id="", turn=0, review=None, watcher=None):
        audit = None
        try:
            op, args = decode(name, raw)
            audit = {"action": op, "id": uuid4().hex, "turn": turn, "call_id": call_id}
            await self._record(audit, "started")
            async with asyncio.timeout(32):
                data = await self.run(scope, op, args, review=review, watcher=watcher)
            result = {"status": "ok", **redact_data(data)}
            await self._record(audit, "success", ref=result.get("ref"), url=result.get("url"),
                               offset=result.get("offset"), next_offset=result.get("next_offset"))
            return result
        except asyncio.CancelledError:
            await self._record(audit, "cancelled")
            raise
        except ReadError as exc:
            result = {"status": "inaccessible", "reason": str(exc)}
        except (ValueError, RecursionError):
            result = {"status": "indisponible", "reason": "Paramètres ou document illisibles."}
        except TimeoutError:
            result = {"status": "indisponible", "reason": "Délai de consultation dépassé."}
        except Exception as exc:
            LOG.warning("Web reading failed (%s)", type(exc).__name__)
            result = {"status": "indisponible", "reason": "Échec du lecteur local."}
        await self._record(audit, "failed", reason=result["reason"])
        return result

    def for_turn(self, incoming, turn):
        watcher = watch_scope(incoming)
        scope = scope_for(incoming)

        async def invoke(raw, *, name, call_id="", review=None):
            return await self.execute(scope, name, raw, call_id=call_id, turn=turn, review=review,
                                      watcher=watcher)
        invoke.notice = ("\nUne veille Web a changé. Consulte jade_web_watch (list puis changes) "
                         "par délégation si besoin avant d’en parler, sans interrompre une demande."
                         if watcher in self.watches.pending else "")
        return invoke


def find(entry, query, offset):
    if not query.strip():
        raise ReadError("Précise le passage à chercher.")
    text = entry.doc.text
    hits = []
    end = None
    for hit in re.compile(re.escape(query.strip()), re.I).finditer(text, offset):
        if len(hits) >= 8:
            end = hit.start()
            break
        pos = hit.start()
        hits.append({"offset": pos, "ligne": 1 + text.count("\n", 0, pos),
                     "passage": text[max(pos-170, 0):hit.end()+260]})
    return {**entry.info(), "items": hits, "next_offset": end}
