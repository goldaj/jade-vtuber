"""An immutable record and dated, revisable observations. No monitoring job."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
import re

from .disclosure import contains_secret, redact_data


GUIDE = (
    "Sur demande explicite du propriétaire, prediction_add note une hypothèse sans la modifier ensuite. "
    "target=jade ou goldaj, value est une chaîne JSON avec claim (énoncé), horizon (date ISO avec fuseau), "
    "test (critère de résolution), probability (pourcentage 0 à 100 ou null), sources (liste de textes ou []). "
    "N’invente ni probabilité ni critère. prediction_list cherche par mots, ID ou auteur, value vide. "
    "target vide pour le bilan global. Pour le détail des décisions, donne l’ID exact. "
    "prediction_resolve avec target=ID et value en JSON contenant verdict (verified, refuted ou undetermined), "
    "reason et sources consigne un jugement demandé par le propriétaire, jamais un fait déduit du temps écoulé. "
    "Garde l’incertitude si les preuves manquent. Ne transforme pas une hypothèse en ordre ni en transaction."
)


def prepare(db):
    db.execute("""CREATE TABLE IF NOT EXISTS jade_predictions (
        id TEXT PRIMARY KEY, created REAL NOT NULL, author TEXT NOT NULL, content TEXT NOT NULL,
        probability REAL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS jade_prediction_reviews (
        seq INTEGER PRIMARY KEY, prediction TEXT NOT NULL REFERENCES jade_predictions(id),
        created REAL NOT NULL, verdict TEXT NOT NULL, reason TEXT NOT NULL, sources TEXT NOT NULL)""")
    db.execute("""CREATE INDEX IF NOT EXISTS jade_prediction_latest
                  ON jade_prediction_reviews(prediction,seq)""")


def _text(value, maximum):
    if (not isinstance(value, str) or not value.strip() or len(value) > maximum or contains_secret(value)
            or any(ord(char) < 32 and char not in "\r\n\t" for char in value)):
        raise ValueError("invalid statement")
    return value.strip()


def _iso(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds")


def _json(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _review(row):
    return {"at": _iso(row["recorded"]), "verdict": row["verdict"],
            "reason": row["reason"], "sources": json.loads(row["sources"])}


def _records(db, target, offset):
    where = (" FROM jade_predictions p LEFT JOIN jade_prediction_reviews r ON "
             " r.seq=(SELECT max(seq) FROM jade_prediction_reviews WHERE prediction=p.id)")
    if re.fullmatch(r"p-[0-9a-f]{16}", target):
        entry = db.execute("SELECT * FROM jade_predictions WHERE id=?", (target,)).fetchone()
        if entry is None:
            return {"status": "introuvable"}
        history = db.execute("""SELECT created AS recorded, verdict, reason, sources
            FROM jade_prediction_reviews WHERE prediction=? ORDER BY seq DESC LIMIT 4 OFFSET ?""",
            (target, offset)).fetchall()
        return {"status": "ok", "id": entry["id"], "at": _iso(entry["created"]), "author": entry["author"],
                **json.loads(entry["content"]), "reviews": [_review(a) for a in history[:3]],
                "next_offset": offset + 3 if len(history) > 3 else None}
    terms = tuple(target.casefold().split())

    def matches(s):
        folded = s.casefold()
        return int(all(term in folded for term in terms))

    db.create_function("contains_terms", 1, matches)
    where += " WHERE contains_terms(p.author || ' ' || p.content || ' ' || coalesce(r.verdict,'open'))"
    stats = db.execute("""SELECT p.author,
        count(*) AS total,
        count(CASE WHEN r.verdict='verified' THEN 1 END) AS verified,
        count(CASE WHEN r.verdict='refuted' THEN 1 END) AS refuted,
        count(CASE WHEN r.verdict='undetermined' THEN 1 END) AS undetermined,
        count(CASE WHEN r.verdict IS NULL THEN 1 END) AS pending,
        count(CASE WHEN r.verdict IN ('verified','refuted') THEN p.probability END) AS scored,
        round(avg(CASE WHEN r.verdict IN ('verified','refuted') THEN
        (p.probability/100.0 - (r.verdict='verified')) *
        (p.probability/100.0 - (r.verdict='verified')) END), 4) AS brier""" +
        where + " GROUP BY p.author ORDER BY p.author").fetchall()
    results = db.execute(
        "SELECT p.id,p.created,p.author,p.content,r.verdict" + where +
        " ORDER BY p.created DESC,p.id LIMIT 4 OFFSET ?", (offset,)).fetchall()
    return {"status": "ok", "by_author": [dict(row) for row in stats],
            "items": [{"id": a["id"], "at": _iso(a["created"]), "author": a["author"],
                       **json.loads(a["content"]), "verdict": a["verdict"] or "open"} for a in results[:3]],
            "next_offset": offset + 3 if len(results) > 3 else None}


def invoke(db, operation, target, value, offset, now):
    if operation == "prediction_list":
        if value or not 0 <= offset < 10000:
            return {"status": "refusé"}
        return redact_data(_records(db, target, offset))
    if offset or len(value) > 1400:
        return {"status": "refusé"}
    content = json.loads(value)
    if not isinstance(content, dict):
        return {"status": "refusé"}
    sources = content.get("sources", [])
    if not isinstance(sources, list) or len(sources) > 3:
        return {"status": "refusé"}
    content["sources"] = [_text(source, 200) for source in sources]
    if operation == "prediction_add":
        content.setdefault("probability", None)
        if target not in ("jade", "goldaj") or set(content) != {"claim","horizon","test","probability","sources"}:
            return {"status": "refusé"}
        content["claim"] = _text(content["claim"], 320)
        content["test"] = _text(content["test"], 240)
        due = datetime.fromisoformat(_text(content["horizon"], 40))
        if due.tzinfo is None:
            return {"status": "refusé", "reason": "timezone_required"}
        due = due.astimezone(timezone.utc).replace(microsecond=0)
        content["horizon"] = due.isoformat(timespec="seconds")
        prob = content["probability"]
        if prob is not None:
            if type(prob) not in (int, float) or not 0 <= prob <= 100 or not math.isfinite(prob):
                return {"status": "refusé"}
            content["probability"] = float(prob)
        raw = _json(content)
        identity = "p-" + hashlib.sha256((target + raw).encode()).hexdigest()[:16]
        if db.execute("SELECT id FROM jade_predictions WHERE id=?", (identity,)).fetchone():
            return {"status": "ok", "id": identity, "changed": False}
        if due.timestamp() <= now:
            return {"status": "refusé", "reason": "horizon_elapsed"}
        db.execute("INSERT INTO jade_predictions VALUES (?,?,?,?,?)", (identity, now, target, raw, prob))
        return {"status": "ok", "id": identity, "changed": True, "at": _iso(now)}
    if (operation != "prediction_resolve" or set(content) != {"sources", "reason", "verdict"}
            or content["verdict"] not in ("verified", "refuted", "undetermined")):
        return {"status": "refusé"}
    if not db.execute("SELECT id FROM jade_predictions WHERE id=?", (target,)).fetchone():
        return {"status": "introuvable"}
    verdict = content["verdict"]
    data = (verdict, _text(content["reason"], 320), _json(content["sources"]))
    previous = db.execute("""SELECT verdict,reason,sources FROM jade_prediction_reviews
                            WHERE prediction=? ORDER BY seq DESC LIMIT 1""", (target,)).fetchone()
    if previous and tuple(previous) == data:
        return {"status": "ok", "id": target, "changed": False, "verdict": verdict}
    db.execute("""INSERT INTO jade_prediction_reviews(prediction,created,verdict,reason,sources)
                  VALUES (?,?,?,?,?)""", (target, now, *data))
    return {"status": "ok", "id": target, "changed": True, "at": _iso(now), "verdict": verdict}
