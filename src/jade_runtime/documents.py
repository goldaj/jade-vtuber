"""DEV-032: private 24-hour document artifacts and verified per-turn permissions.

No generated file is executed. The model writes UTF-8 content via a bounded
tool; the server renders a file and returns an opaque attachment reference.
"""
from __future__ import annotations

import asyncio
from contextlib import closing
import csv
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from urllib.parse import quote
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

from .memory_store import identity_of
from .session_logging import event
from .disclosure import contains_secret, redact_text

TTL_SECONDS = 24 * 60 * 60
MAX_TEXT = 180_000
MAX_BYTES = 8 * 1024 * 1024
ID_RE = re.compile(r"[a-f0-9]{32}\Z")
NAME_RE = re.compile(r"[A-Za-z0-9À-ÿ _().-]{1,100}\.[A-Za-z0-9]{1,12}\Z")
MIMES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".zip": "application/zip",
    ".txt": "text/plain", ".md": "text/markdown", ".csv": "text/csv",
    ".html": "text/html", ".htm": "text/html", ".py": "text/x-python",
    ".js": "text/javascript", ".ts": "text/plain", ".css": "text/css",
    ".json": "application/json", ".xml": "application/xml",
}


DOCUMENT_TOOL = {
    "type": "function", "function": {
        "name": "jade_create_document",
        "description": (
            "Créer réellement UNE pièce jointe téléchargeable, UNIQUEMENT "
            "sur demande explicite de l'interlocuteur autorisé. Contenu intégral "
            "UTF-8 du fichier, pas une URL ni une description. Formats PDF/DOCX/TXT/"
            "CSV/XLSX/HTML/PY/JS/CSS/JSON et autres extensions de texte. "
            "Pour .xlsx, content est du CSV ; pour .zip, un objet JSON "
            "chemin relatif → contenu texte de chaque fichier du projet. "
            "Ne jamais créer de fichier spontanément. Ne présume pas du succès."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {"type": "string", "description": "Nom et extension du fichier"},
                "content": {"type": "string", "description": "Contenu entier ; JSON de fichiers pour ZIP"},
            },
            "required": ["filename", "content"],
            "additionalProperties": False,
        },
    },
}

DOCUMENT_PROMPT = (
    "\n\nDocuments DEV-032 : sur demande explicite du propriétaire vérifié, ou si tu "
    "choisis librement d'accepter la demande d'un autre interlocuteur, utilise jade_create_document "
    "pour créer un véritable fichier. Aucun secret ni mot de passe dans le contenu. "
    "Sur mobile et Discord le transport peut livrer une pièce jointe ; sur micro PC et Twitch, "
    "le document reste dans ton espace de travail local. Ne promets pas de livraison sur ces sources "
    "et ne prononce ni n'imprime de lien URL. Le résultat de création ne prouve pas une livraison. "
    "Respecte strictement toute extension demandée. Par défaut, choisis PDF pour une lecture, "
    "DOCX pour un document éditable, CSV/XLSX pour un tableau, et HTML si on demande du code "
    "ou un site sans langage spécifié ; .py pour Python. Pour plusieurs fichiers, utilise "
    "un ZIP dont content est le JSON des fichiers relatifs (index.html, style.css...). "
    "En Discord public ou vocal, n'inclus aucune information privée provenant "
    "d'autres canaux ou personnes dans le fichier, sauf publication explicitement "
    "autorisée par le propriétaire. Évite tout envoi spontané. "
    "Tu peux ensuite relire le texte généré via jade_runtime_action document_list/document_read. "
    "Pour faire mûrir une idée dictée, reprends le fil et distingue décisions, propositions et inconnues. "
    "Selon le besoin, structure un projet (objectif, contraintes, étapes, questions ouvertes), une expérience "
    "(hypothèse, protocole, critère de réfutation), une note de recherche (sources, options écartées) ou "
    "une tâche pour Codex (besoin utilisateur, périmètre, critères observables). Reste en conversation "
    "sans demande de fichier. Pour un export éditable demandé, utilise DOCX avec # titre, ## section et "
    "- pour les listes. Ne prétends pas avoir modifié un dépôt ou transmis quoi que ce soit à un tiers."
)

DOCUMENT_ALLOWED_PROMPT = (
    "\nOutil jade_create_document disponible et autorisé POUR CETTE CONVERSATION. "
    "Si le propriétaire te demande explicitement un fichier, utilise cet outil ; "
    "pour les autres utilisateurs, tu peux accepter ou refuser explicitement. "
    "Ne confonds pas création locale et livraison de la pièce jointe."
)
DOCUMENT_DENIED_PROMPT = (
    "\nL'outil de création de fichiers n'est pas accordé à CET interlocuteur "
    "sur ce canal. S'il le demande, explique que son compte n'est pas autorisé. "
    "N'affirme jamais que Discord est techniquement incapable de recevoir des fichiers."
)


@dataclass(frozen=True)
class Attachment:
    id: str
    name: str
    mime: str
    size: int
    expires_at: float

    def public(self) -> dict:
        return {"id": self.id, "name": self.name, "size": self.size,
                "expires_at": datetime.fromtimestamp(
                    self.expires_at, timezone.utc).isoformat(),
                "url": "/api/documents/" + self.id}


def _docx(content: str) -> bytes:
    def paragraph(line):
        match = re.match(r"^(#{1,3}|-) +(.+)$", line)
        mark, text = match.groups() if match else ("", line)
        heading = mark.startswith("#")
        size = {"#": 38, "##": 30, "###": 25}.get(mark, 22)
        props = ('<w:spacing w:before="220" w:after="100"/>' if heading
                 else '<w:spacing w:after="90" w:line="288" w:lineRule="auto"/>')
        if heading:
            props = "<w:keepNext/>" + props + f'<w:outlineLvl w:val="{len(mark) - 1}"/>'
        if mark == "-":
            props += '<w:ind w:left="400" w:hanging="300"/>'
            text = "•  " + text
        emph = '<w:b/><w:color w:val="235744"/>' if heading else ""
        return (f'<w:p><w:pPr>{props}</w:pPr><w:r><w:rPr>{emph}<w:sz w:val="{size}"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>')

    paragraphs = "".join(paragraph(line) for line in content.splitlines() or [""])
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body>' + paragraphs + '<w:sectPr/></w:body></w:document>')
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml",
            '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '</Types>')
        archive.writestr("_rels/.rels",
            '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>')
        archive.writestr("word/document.xml", document)
    return out.getvalue()


def _xlsx(content: str) -> bytes:
    rows = csv.reader(StringIO(content))
    xml_rows = []
    for i, row in enumerate(rows, 1):
        if i > 5000 or len(row) > 100:
            raise ValueError("tableau trop grand")
        cells = "".join(
            '<c t="inlineStr"><is><t xml:space="preserve">'
            + escape(value) + '</t></is></c>'
            for value in row
        )
        xml_rows.append(f'<row r="{i}">{cells}</row>')
    sheet = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
             '<sheetData>' + "".join(xml_rows) + '</sheetData></worksheet>')
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml",
            '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '</Types>')
        archive.writestr("_rels/.rels",
            '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>')
        archive.writestr("xl/workbook.xml",
            '<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Feuille1" sheetId="1" r:id="rId1"/></sheets></workbook>')
        archive.writestr("xl/_rels/workbook.xml.rels",
            '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/></Relationships>')
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
    return out.getvalue()


def _pdf(content: str) -> bytes:
    # Portable stdlib fallback: readable, multi-page, Windows-1252 text-only PDF.
    # DOCX preserves full Unicode and is preferable for non-Latin documents.
    lines = []
    for line in content.splitlines() or [""]:
        while len(line) > 94:
            lines.append(line[:94])
            line = line[94:]
        lines.append(line)
    pages = [lines[i:i + 49] for i in range(0, len(lines), 49)] or [[]]
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>", b"", 
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    kids = []
    for page in pages:
        page_id = len(objects) + 1
        kids.append(f"{page_id} 0 R")
        instructions = [b"BT /F1 11 Tf 48 790 Td 14 TL"]
        for line in page:
            safe = line.encode("cp1252", "replace").replace(b"\\", b"\\\\")
            safe = safe.replace(b"(", b"\\(").replace(b")", b"\\)")
            instructions.append(b"(" + safe + b") Tj T*")
        instructions.append(b"ET")
        stream = b"\n".join(instructions) + b"\n"
        objects.append((f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                        f"/Resources << /Font << /F1 3 0 R >> >> "
                        f"/Contents {page_id + 1} 0 R >>").encode("ascii"))
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode()
                       + stream + b"endstream")
    objects[1] = (f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(pages)} >>").encode()
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, data in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + data + b"\nendobj\n"
    start = len(out)
    out += f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode()
    for offset in offsets[1:]:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{start}\n%%EOF\n").encode()
    return bytes(out)


def _zip_site(content: str) -> bytes:
    files = json.loads(content)
    if not isinstance(files, dict) or not 1 <= len(files) <= 20:
        raise ValueError("ZIP : objet JSON de 1 à 20 fichiers attendu")
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        for name, source in files.items():
            parts = name.split("/") if isinstance(name, str) else ()
            if (not 1 <= len(parts) <= 5 or any(
                    part in ("", ".", "..") or part.startswith(".") or
                    not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*", part)
                    for part in parts) or not isinstance(source, str)
                    or len(source) > MAX_TEXT):
                raise ValueError("chemin ou contenu ZIP interdit")
            archive.writestr(name, source.encode("utf-8"))
    return out.getvalue()


def _render(name: str, content: str) -> bytes:
    suffix = Path(name).suffix.lower()
    if suffix == ".pdf":
        return _pdf(content)
    if suffix == ".docx":
        return _docx(content)
    if suffix == ".xlsx":
        return _xlsx(content)
    if suffix == ".zip":
        return _zip_site(content)
    return content.encode("utf-8")


class DocumentStore:
    def __init__(self, directory: str | Path):
        self.directory = Path(directory).expanduser()
        if not self.directory.is_absolute() or self.directory.is_symlink():
            raise ValueError("document directory must be absolute and private")
        self.directory.mkdir(parents=True, exist_ok=True)

    def _metadata(self, document_id: str) -> Path:
        if not ID_RE.fullmatch(document_id):
            raise ValueError("invalid document id")
        return self.directory / (document_id + ".json")

    def _load(self, document_id: str) -> dict | None:
        try:
            return json.loads(self._metadata(document_id).read_text(encoding="utf-8"))
        except (OSError, ValueError, KeyError):
            return None

    def _write_metadata(self, data: dict) -> None:
        path = self._metadata(data["id"])
        temp = self.directory / (data["id"] + ".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, path)

    def prune(self, now: float | None = None) -> None:
        now = time.time() if now is None else now
        for metadata in self.directory.glob("*.json"):
            data = self._load(metadata.stem)
            if not data:
                continue
            if data.get("expires_at", 0) <= now:
                (self.directory / (metadata.stem + ".bin")).unlink(missing_ok=True)
                (self.directory / (metadata.stem + ".source")).unlink(missing_ok=True)
                if not data.get("discord") or now > data["expires_at"] + 7 * TTL_SECONDS:
                    metadata.unlink(missing_ok=True)

    def create(self, filename: str, content: str, *, scope="") -> Attachment:
        if (not isinstance(filename, str) or not NAME_RE.fullmatch(filename)
                or filename in (".", "..") or not isinstance(content, str)
                or not content or len(content) > MAX_TEXT
                or any(ord(char) < 32 for char in filename)):
            raise ValueError("nom, format ou contenu de document invalide")
        if contains_secret(filename) or contains_secret(content):
            raise ValueError("contenu potentiellement secret")
        # A ZIP's JSON may escape the embedded content, so also check the
        # actual decoded strings before rendering the archive.
        if Path(filename).suffix.lower() == ".zip":
            entries = json.loads(content)
            if isinstance(entries, dict) and any(
                contains_secret(key) or (isinstance(value, str) and contains_secret(value))
                for key, value in entries.items()
            ):
                raise ValueError("contenu potentiellement secret")
        data = _render(filename, content)
        if not data or len(data) > MAX_BYTES:
            raise ValueError("document trop volumineux")
        self.prune()
        key = secrets.token_hex(16)
        expiry = time.time() + TTL_SECONDS
        (self.directory / (key + ".bin")).write_bytes(data)
        meta = {"id": key, "name": filename, "mime": MIMES.get(
                Path(filename).suffix.lower(), "text/plain"),
                "size": len(data), "expires_at": expiry, "discord": []}
        try:
            if scope:
                # The text we just generated, never a path selected by the model.
                (self.directory / (key + ".source")).write_text(content, encoding="utf-8")
                meta["scope"] = scope
            self._write_metadata(meta)
        except Exception:
            (self.directory / (key + ".bin")).unlink(missing_ok=True)
            (self.directory / (key + ".source")).unlink(missing_ok=True)
            raise
        return Attachment(key, filename, meta["mime"], len(data), expiry)

    def read(self, document_id: str) -> tuple[Attachment, bytes] | None:
        data = self._load(document_id)
        if not data or data.get("expires_at", 0) <= time.time():
            self.prune()
            return None
        try:
            payload = (self.directory / (document_id + ".bin")).read_bytes()
            attachment = Attachment(data["id"], data["name"], data["mime"],
                                    data["size"], data["expires_at"])
            return (attachment, payload) if len(payload) == attachment.size else None
        except (OSError, KeyError, ValueError):
            return None

    def query_generated(self, scope, operation, target, offset):
        if not scope or type(offset) is not int or not 0 <= offset < 180000:
            return {"status": "refusé"}
        if operation == "document_list":
            self.prune()
            rows = []
            for path in self.directory.glob("*.json"):
                data = self._load(path.stem)
                if (data and data.get("scope") == scope and data.get("expires_at", 0) > time.time()
                        and target.casefold() in data.get("name", "").casefold()):
                    rows.append({"id": data["id"], "name": redact_text(data["name"]),
                                 "expires_at": data["expires_at"]})
            rows.sort(key=lambda x: (-x["expires_at"], x["id"]))
            page = rows[offset:offset+20]
            return {"status": "ok", "items": page,
                    "next_offset": offset+len(page) if offset+len(page) < len(rows) else None}
        if operation != "document_read" or not ID_RE.fullmatch(target):
            return {"status": "refusé"}
        data = self._load(target)
        if not data or data.get("scope") != scope or data.get("expires_at", 0) <= time.time():
            return {"status": "indisponible"}
        try:
            path = self.directory / (target + ".source")
            if path.is_symlink() or path.stat().st_size > MAX_TEXT * 4:
                return {"status": "refusé"}
            content = redact_text(path.read_text(encoding="utf-8"))
            end = min(len(content), offset + 3500)
            return {"status": "ok", "name": redact_text(data["name"]),
                    "text": content[offset:end], "next_offset": end if end < len(content) else None}
        except (OSError, UnicodeError):
            return {"status": "indisponible"}

    def path(self, attachment: Attachment) -> Path:
        if self.read(attachment.id) is None:
            raise FileNotFoundError("document expired")
        return self.directory / (attachment.id + ".bin")

    def mark_discord(self, attachments: tuple[Attachment, ...],
                     channel_id: str, message_id: int) -> None:
        for attachment in attachments:
            data = self._load(attachment.id)
            if data and data["expires_at"] > time.time():
                data.setdefault("discord", []).append({
                    "channel": str(channel_id), "message": int(message_id)})
                self._write_metadata(data)

    def expired_discord(self) -> list[tuple[str, str, int]]:
        self.prune()
        results = []
        for path in self.directory.glob("*.json"):
            data = self._load(path.stem)
            if data and data.get("expires_at", 0) <= time.time():
                for item in data.get("discord", []):
                    results.append((data["id"], item["channel"], item["message"]))
        return results

    def ack_discord(self, document_id: str, channel: str, message: int) -> None:
        data = self._load(document_id)
        if data:
            data["discord"] = [x for x in data.get("discord", [])
                               if (x["channel"], x["message"]) != (channel, message)]
            if not data["discord"] and data["expires_at"] <= time.time():
                self._metadata(document_id).unlink(missing_ok=True)
            else:
                self._write_metadata(data)


class DocumentAction:
    def __init__(self, store: DocumentStore, allowed: bool, *,
                 owner_verified: bool = False, scope="", local_only=False):
        self.store = store
        self.scope = scope
        self.local_only = local_only
        self.created_count = 0
        self.allowed = allowed
        self.owner_verified = owner_verified
        self.attachments: list[Attachment] = []

    async def create_document(self, raw: str) -> dict:
        if not self.allowed:
            return {"status": "refusé", "reason": "not_authorized"}
        if self.created_count >= 4 or len(raw) > MAX_TEXT + 4000:
            return {"status": "refusé", "reason": "limit_reached"}
        try:
            args = json.loads(raw)
            if not isinstance(args, dict) or set(args) != {"filename", "content"}:
                raise ValueError("invalid fields")
            artifact = await asyncio.to_thread(
                self.store.create, args["filename"], args["content"], scope=self.scope)
        except (ValueError, TypeError, OSError):
            return {"status": "erreur", "reason": "invalid_or_unavailable"}
        self.created_count += 1
        if not self.local_only:
            self.attachments.append(artifact)
        return {"status": "created", "filename": artifact.name, "id": artifact.id,
                "delivery": "local_only" if self.local_only else "attachment_planned",
                "expires_in_seconds": TTL_SECONDS}


class DocumentService:
    def __init__(self, directory: str | Path, *, memory_store=None,
                 identity_db_path: str | Path | None = None,
                 access_mode: str = "all", allowed_discord_ids=()):
        if access_mode not in ("owner", "allowlist", "all"):
            raise ValueError("invalid document access mode")
        self.store = DocumentStore(directory)
        self.memory_store = memory_store
        self.identity_db_path = (Path(identity_db_path).expanduser()
                                 if identity_db_path is not None else None)
        self.access_mode = access_mode
        self.allowed_discord_ids = frozenset(str(x) for x in allowed_discord_ids)
        self._cleaner: asyncio.Task | None = None

    async def start(self):
        await asyncio.to_thread(self.store.prune)

        async def clean():
            while True:
                await asyncio.sleep(60)
                await asyncio.to_thread(self.store.prune)

        self._cleaner = asyncio.create_task(clean(), name="jade-document-retention")

    async def close(self):
        if self._cleaner:
            self._cleaner.cancel()
            await asyncio.gather(self._cleaner, return_exceptions=True)

    def _linked_owner_on_disk(self, key: tuple[str, str]) -> bool:
        """Read existing verified account links without enabling memory.

        JADE_MEMORY_ENABLED controls memory processing, not account linkage.
        The private SQLite store is opened read-only; no identity is created
        from a Discord username, speech transcript or unverified handle.
        """
        path = self.identity_db_path
        if path is None or not path.is_absolute() or not path.is_file():
            return False
        # sqlite3.Connection's context manager commits/rolls back but does NOT
        # close the handle. Windows must release it before temporary DB cleanup.
        with closing(sqlite3.connect(
            path.as_uri() + "?mode=ro", uri=True, timeout=2
        )) as db:
            row = db.execute("""
                SELECT 1 FROM identities AS discord
                JOIN identities AS owner ON owner.person_id = discord.person_id
                WHERE discord.platform=? AND discord.account_id=?
                  AND owner.platform='microphone' AND owner.account_id='goldaj'
                LIMIT 1
            """, key).fetchone()
        return row is not None

    async def _authority(self, incoming):
        key = identity_of(incoming)
        owner = key == ("microphone", "goldaj")
        if key is not None and not owner:
            try:
                owner = (await asyncio.to_thread(self.memory_store.is_goldaj, key)
                         if self.memory_store is not None else
                         await asyncio.to_thread(self._linked_owner_on_disk, key))
            except (ValueError, OSError, sqlite3.Error):
                owner = False
        # Scope of the generated work, not a new identity or permission.
        canonical = ("microphone", "goldaj") if owner else key
        scope = (hashlib.sha256(json.dumps(canonical).encode()).hexdigest()
                 if canonical else "")
        return key, owner, scope

    async def for_turn(self, incoming) -> DocumentAction:
        key, owner, scope = await self._authority(incoming)
        eligible = key is not None
        permitted = bool(eligible and (owner or self.access_mode == "all"
                     or (self.access_mode == "allowlist" and key[0] == "discord"
                         and key[1] in self.allowed_discord_ids)))
        event("document_access_decision", source_platform=incoming.platform,
              permitted=permitted, verified_owner=owner,
              reason="verified_identity" if eligible else "missing_verified_identity",
              access_mode=self.access_mode)
        return DocumentAction(self.store, permitted, owner_verified=owner, scope=scope,
                              local_only=incoming.platform not in ("mobile", "discord", "discord_voice"))

    async def query(self, incoming, operation, target, offset):
        _, _, scope = await self._authority(incoming)
        return await asyncio.to_thread(self.store.query_generated, scope, operation, target, offset)
