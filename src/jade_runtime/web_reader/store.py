"""Temporary full documents, separate from Jade's history and prompt."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

from .extract import Document
from .transport import ReadError

DAY = 86400
FRESH = 300
CAPACITY = 64 * 1024 * 1024
WINDOW = 5600


def scope_for(incoming):
    key = [*incoming.history_key, incoming.account_id or incoming.speaker_id or ""]
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()


def stamp(now):
    return datetime.fromtimestamp(now, timezone.utc).isoformat(timespec="seconds")


def _merge(ranges, left, right):
    result = []
    for a, b in sorted([*ranges, [left, right]]):
        if result and result[-1][1] >= a:
            result[-1][1] = max(result[-1][1], b)
        else:
            result.append([a, b])
    return result


@dataclass
class Entry:
    ref: str
    time: float
    doc: Document
    ranges: list

    def info(self):
        return {"ref": self.ref, "url": self.doc.url, "titre": self.doc.title,
                "date_lecture": stamp(self.time), "format": self.doc.kind,
                "longueur": len(self.doc.text), "limites": self.doc.gaps,
                "liens": len(self.doc.links), "sections": len(self.doc.sections),
                **self.doc.extra}


class Store:
    def __init__(self, path: Path, clock=time.time):
        self.path, self.clock = Path(path), clock
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS pages (
                    ref TEXT PRIMARY KEY, scope TEXT NOT NULL, url TEXT NOT NULL,
                    created REAL NOT NULL, visited REAL NOT NULL, payload BLOB NOT NULL, ranges TEXT DEFAULT '[]');
                CREATE INDEX IF NOT EXISTS pages_lookup ON pages(scope,created DESC);
                CREATE TABLE IF NOT EXISTS notes (
                    ref TEXT REFERENCES pages ON DELETE CASCADE, task TEXT, pos INTEGER,
                    until_pos INTEGER, text TEXT, PRIMARY KEY(ref,task,pos));
            """)
            if "visited" not in {r[1] for r in db.execute("PRAGMA table_info(pages)")}:
                db.execute("ALTER TABLE pages ADD COLUMN visited REAL NOT NULL DEFAULT 0")
                db.execute("UPDATE pages SET visited=created")
            self._purge(db)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=3)
        try:
            db.execute("PRAGMA synchronous=NORMAL")
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                yield db
        finally:
            db.close()

    def _purge(self, db):
        db.execute("DELETE FROM pages WHERE created<=?", (self.clock()-DAY,))
        db.execute("""DELETE FROM pages WHERE ref IN (
            SELECT ref FROM (SELECT ref, sum(length(payload)) OVER (
            ORDER BY created DESC, rowid DESC) AS volume, row_number() OVER (
            ORDER BY created DESC, rowid DESC) AS n FROM pages)
            WHERE volume>? OR n>180)""", (CAPACITY,))

    def purge(self):
        with self.connect() as db:
            self._purge(db)

    def put(self, scope, doc):
        payload = json.dumps(asdict(doc), ensure_ascii=False).encode()
        if len(payload) > CAPACITY // 4:
            raise ReadError("Document trop grand pour le cache.")
        ref, now = uuid4().hex[:16], self.clock()
        with self.connect() as db:
            db.execute("INSERT INTO pages(ref,scope,url,created,visited,payload) VALUES(?,?,?,?,?,?)",
                       (ref, scope, doc.url, now, now, payload))
            self._purge(db)
        return Entry(ref, now, doc, [])

    def get(self, scope, ref="", *, url=None):
        with self.connect() as db:
            row = db.execute("""SELECT ref,created,payload,ranges FROM pages
                  WHERE scope=? AND created>? AND (?='' OR ref=?) AND (? IS NULL OR
                  (url=? AND json_extract(CAST(payload AS TEXT),'$.kind') IN ('html','navigateur','texte','PDF')))
                  ORDER BY visited DESC,rowid DESC LIMIT 1""",
                             (scope, self.clock()-(FRESH if url else DAY), ref, ref, url, url)).fetchone()
        if row:
            return Entry(row[0], row[1], Document(**json.loads(row[2])), json.loads(row[3]))
        if url is None:
            raise ReadError("Page inconnue ou expirée. Rouvre son adresse.")
        return None

    def recent(self, scope):
        with self.connect() as db:
            rows = db.execute("""SELECT ref,created,url,json_extract(CAST(payload AS TEXT),'$.title')
                            FROM pages WHERE scope=? AND created>?
                            ORDER BY visited DESC,rowid DESC LIMIT 10""",
                              (scope, self.clock()-DAY,))
            return [{"ref": ref, "date_lecture": stamp(created), "url": url, "titre": title}
                    for ref, created, url, title in rows]

    def read(self, scope, entry, start, *, size=WINDOW):
        doc, ref = entry.doc, entry.ref
        n = len(doc.text)
        if start > n:
            raise ReadError("Position au-delà du texte.")
        end = min(start+size, n)
        if end < n:
            brk = doc.text.rfind("\n", start+size//2, end)
            if brk >= 0:
                end = brk+1
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT ranges FROM pages WHERE scope=? AND ref=?", (scope, ref)).fetchone()
            if not row:
                raise ReadError("Page expirée.")
            ranges = _merge(json.loads(row[0]), start, end)
            db.execute("UPDATE pages SET ranges=?, visited=? WHERE ref=?",
                       (json.dumps(ranges), self.clock(), ref))
        first_missing = ranges[0][1] if ranges[0][0] == 0 else 0
        count = sum(b-a for a, b in ranges)
        return {**entry.info(), "offset": start,
                "next_offset": end if end < n else None, "caractères_fournis": count,
                "premier_manquant": first_missing if first_missing < n else None,
                "extraction_entièrement_fournie": bool(n and count == n),
                "ligne": 1 + doc.text.count("\n", 0, start),
                "titres": [(pos, name) for pos, name in doc.sections if start <= pos < end][:12],
                "texte": doc.text[start:end]}
