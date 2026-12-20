"""Opt-in local watches. Only public GETs run in the background, no AI calls."""
from __future__ import annotations

import asyncio
from collections import Counter
import hashlib
import json
import logging
import sqlite3
from uuid import uuid4

from ..memory_store import identity_of
from .extract import TEXT_ONLY_LIMITS
from .store import stamp
from .transport import ReadError

LOG = logging.getLogger("jade.web.watch")
MAX_ACTIVE = 16


def watch_scope(incoming):
    key = identity_of(incoming) or incoming.history_key
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()


def _changes(before, after):
    """Keep concrete changed lines, even in a long mostly unchanged document."""
    def lines(text):
        for line in text.splitlines():
            line = " ".join(line.split())
            for index in range(0, len(line), 360):
                yield line[index:index+360]

    a, b = Counter(lines(before)), Counter(lines(after))
    added, removed = b-a, a-b
    if not added and not removed:
        return None
    return json.dumps({"ajouts": list(added)[:6], "retraits": list(removed)[:6],
                       "nouveaux_blocs": added.total(), "anciens_blocs": removed.total()},
                      ensure_ascii=False)


class Watches:
    def __init__(self, store, load):
        self.store, self.load = store, load
        self.pending = set()
        self.wake = asyncio.Event()
        self.lock = asyncio.Lock()
        self.runner = None
        with store.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS watches (
                id TEXT PRIMARY KEY, scope TEXT NOT NULL, url TEXT NOT NULL,
                title TEXT NOT NULL, interval INTEGER NOT NULL, checked REAL NOT NULL,
                due REAL NOT NULL, baseline TEXT NOT NULL, diff TEXT, changed REAL,
                unread INTEGER DEFAULT 0, error TEXT, kind TEXT, UNIQUE(scope,url))""")
            if "kind" not in {r[1] for r in db.execute("PRAGMA table_info(watches)")}:
                db.execute("ALTER TABLE watches ADD COLUMN kind TEXT")
            self.pending = {r[0] for r in db.execute("SELECT scope FROM watches WHERE unread>0")}

    def start(self):
        if self.runner is None:
            self.runner = asyncio.create_task(self._loop(), name="jade-public-page-watches")

    async def close(self):
        if self.runner:
            self.runner.cancel()
            await asyncio.gather(self.runner, return_exceptions=True)
            self.runner = None

    def _add(self, scope, entry, minutes):
        if not 15 <= minutes <= 10080:
            raise ReadError("Indique un intervalle entre 15 minutes et 7 jours.")
        doc = entry.doc
        if doc.kind not in ("html", "navigateur", "texte", "PDF") or not doc.text:
            raise ReadError("Ouvre la page Web à suivre avant de créer sa veille.")
        if len(doc.text) > 400000 or set(doc.gaps) - TEXT_ONLY_LIMITS:
            raise ReadError("La lecture de référence doit être stable et tenir en 400 000 caractères.")
        now = self.store.clock()
        with self.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT id FROM watches WHERE scope=? AND url=?", (scope, doc.url)).fetchone()
            if row:
                db.execute("UPDATE watches SET interval=?,due=? WHERE id=?",
                           (minutes, now+minutes*60, row[0]))
                return {"veille": row[0], "minutes": minutes, "action": "intervalle modifié"}
            if db.execute("SELECT count(*) FROM watches").fetchone()[0] >= MAX_ACTIVE:
                raise ReadError("Limite de 16 veilles locales, retire une veille inutilisée.")
            key = uuid4().hex[:12]
            db.execute("""INSERT INTO watches(id,scope,url,title,interval,checked,due,baseline,kind)
                          VALUES(?,?,?,?,?,?,?,?,?)""",
                       (key, scope, doc.url, doc.title, minutes, entry.time, now+minutes*60,
                        doc.text, doc.kind))
            return {"veille": key, "minutes": minutes, "action": "créée",
                    "suivi": "texte extrait", "limites": doc.gaps}

    def _get(self, scope, key):
        with self.store.connect() as db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT * FROM watches WHERE scope=? AND id=?", (scope, key)).fetchone()
            if not row:
                raise ReadError("Veille inconnue dans cette conversation.")
            return dict(row)

    def _list(self, scope):
        with self.store.connect() as db:
            rows = db.execute("""SELECT id,title,url,interval,checked,due,unread,error
                FROM watches WHERE scope=? ORDER BY unread DESC, checked DESC""", (scope,))
            return {"veilles": [{"veille": key, "titre": title, "url": url, "minutes": minutes,
                                 "dernier_succès": stamp(checked), "prochain": stamp(due),
                                 "changements_non_lus": unread, "erreur": error}
                                for key, title, url, minutes, checked, due, unread, error in rows]}

    def _finish(self, item, doc, error):
        now = self.store.clock()
        delta = _changes(item["baseline"], doc.text) if doc else None
        with self.store.connect() as db:
            values = [now+item["interval"]*60, error]
            fields = ["due=?", "error=?"]
            if doc:
                fields.extend(["checked=?", "title=?", "baseline=?"])
                values.extend([now, doc.title, doc.text])
            if delta:
                fields.extend(["diff=?", "changed=?", "unread=unread+1"])
                values.extend([delta, now])
            db.execute("UPDATE watches SET "+",".join(fields)+" WHERE id=?", [*values, item["id"]])
        return bool(delta)

    def _ack(self, item, remove):
        with self.store.connect() as db:
            op = "DELETE FROM watches" if remove else "UPDATE watches SET unread=0"
            db.execute(op+" WHERE id=?", (item["id"],))
            return bool(db.execute("SELECT 1 FROM watches WHERE scope=? AND unread>0",
                                   (item["scope"],)).fetchone())

    async def check(self, item):
        doc, error = None, None
        try:
            async with asyncio.timeout(30):
                mode = "navigateur" if item["kind"] == "navigateur" else "actualiser"
                candidate = await self.load(item["url"], mode)
            if ((item["kind"] and candidate.kind != item["kind"]) or not candidate.text
                    or set(candidate.gaps) - TEXT_ONLY_LIMITS or len(candidate.text) > 400000):
                raise ReadError("Contenu incomplet, version précédente conservée.")
            doc = candidate
        except ReadError as exc:
            error = str(exc)
        except Exception as exc:
            error = "Échec de lecture, version précédente conservée."
            LOG.warning("Page watch failed (%s)", type(exc).__name__)
        changed = await asyncio.to_thread(self._finish, item, doc, error)
        if changed:
            self.pending.add(item["scope"])
        return {"veille": item["id"], "modification": changed if not error else None, "erreur": error}

    async def manage(self, scope, page_scope, action, ref, minutes):
        if action == "list":
            return await asyncio.to_thread(self._list, scope)
        async with self.lock:
            if action == "add":
                entry = await asyncio.to_thread(self.store.get, page_scope, ref)
                result = await asyncio.to_thread(self._add, scope, entry, minutes or 60)
                self.wake.set()
                return result
            item = await asyncio.to_thread(self._get, scope, ref)
            if action == "check":
                return await self.check(item)
            if action not in ("remove", "changes"):
                raise ReadError("Action de veille inconnue.")
            if not await asyncio.to_thread(self._ack, item, action == "remove"):
                self.pending.discard(scope)
            if action == "remove":
                self.wake.set()
                return {"veille": ref, "action": "supprimée"}
            return {"veille": ref, "url": item["url"], "titre": item["title"],
                    "dernière_modification": stamp(item["changed"]) if item["changed"] else None,
                    "nombre_non_lu": item["unread"], "erreur": item["error"],
                    "dernières_différences": json.loads(item["diff"]) if item["diff"] else None}

    def _due(self):
        with self.store.connect() as db:
            return db.execute("SELECT due,scope,id FROM watches ORDER BY due LIMIT 1").fetchone()

    async def _loop(self):
        while True:
            try:
                self.wake.clear()
                next_one = await asyncio.to_thread(self._due)
                delay = min(3600, max(0, next_one[0]-self.store.clock())) if next_one else 3600
                if delay > 0:
                    try:
                        await asyncio.wait_for(self.wake.wait(), timeout=delay)
                    except TimeoutError:
                        await asyncio.to_thread(self.store.purge)
                    continue
                async with self.lock:
                    current = await asyncio.to_thread(self._due)
                    if current and current[0] <= self.store.clock():
                        await self.check(await asyncio.to_thread(self._get, *current[1:]))
                await asyncio.sleep(2)
            except Exception as exc:
                LOG.warning("Watch check postponed (%s)", type(exc).__name__)
                await asyncio.sleep(60)
