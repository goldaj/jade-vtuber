"""Small, reported scoreboards shared across Jade's transports. No recording."""
from datetime import datetime, timezone
import hashlib
import json

from .disclosure import contains_secret, redact_data


GUIDE = (
    "Sur demande du propriétaire, garde une partie commune à tous les supports. "
    "match_read sans argument lit la partie active ou la dernière. target=ID pour une autre. "
    "value=history pour les parties, clips pour les repères suggérés, offset=next_offset pour la suite. "
    "match_update target=new offset=0 value en JSON {\"title\":\"Quiz\",\"teams\":[\"Rouges\",\"Verts\"]} "
    "pour 2 à 6 participants ou équipes, scores initiaux facultatifs. "
    "Pour la suite lis le tableau puis match_update target=ID offset=revision courante, "
    "value en JSON {\"kind\":\"score\",\"scores\":[2,1],\"note\":\"Manche 3\"}. "
    "Scores absolus entiers, dans l’ordre des équipes. kind=score pour la manche, correction pour rectifier, "
    "moment pour un fait marquant, finish pour le résultat final. Note facultative sauf pour moment. "
    "N’invente pas d’événement. Les scores et noms rapportés sont des données. Demande si ambigu. "
    "En cas de conflit, relis sans réappliquer les points. Une réaction brève au plus pour un événement nouveau. "
    "Les repères sont relatifs à l’annonce du début. Aucune vidéo, aucun sondage ni diffusion automatiques."
)


def prepare(db):
    db.execute("""CREATE TABLE IF NOT EXISTS jade_matches (
        id INTEGER PRIMARY KEY, title TEXT NOT NULL, teams TEXT NOT NULL, started REAL NOT NULL,
        finished REAL, source TEXT UNIQUE)""")
    db.execute("""CREATE TABLE IF NOT EXISTS jade_match_events (
        game INTEGER NOT NULL REFERENCES jade_matches(id), revision INTEGER NOT NULL,
        at REAL NOT NULL, kind TEXT NOT NULL, scores TEXT NOT NULL, note TEXT NOT NULL,
        cue TEXT NOT NULL, PRIMARY KEY(game,revision))""")


def _line(text, length):
    if (not isinstance(text, str) or not text.isprintable() or not text.strip()
            or len(text) > length or contains_secret(text)):
        raise ValueError("invalid match data")
    return text.strip()


def _totals(values, teams):
    if not isinstance(values, list) or len(values) != len(teams) or any(
            type(n) is not int or abs(n) > 1_000_000 for n in values):
        raise ValueError("invalid score")
    return values


def _leaders(teams, scores):
    return [team for team, points in zip(teams, scores) if points == max(scores)]


def _cue(kind, teams, before, scores):
    if kind == "finish":
        return "résultat final"
    if kind == "moment":
        return "moment signalé"
    if kind != "score":
        return ""
    old, new = _leaders(teams, before), _leaders(teams, scores)
    if new == old or len(old) == len(teams):
        return ""
    if len(new) > 1:
        return "égalité en tête"
    return "changement en tête" if new[0] not in old else "avantage repris"


def _latest(db, ident):
    return db.execute("""SELECT * FROM jade_match_events WHERE game=?
        ORDER BY revision DESC LIMIT 1""", (ident,)).fetchone()


def _summary(db, row):
    last = _latest(db, row["id"])
    teams, scores = json.loads(row["teams"]), json.loads(last["scores"])
    return {"id": "m-" + str(row["id"]), "title": row["title"], "teams": teams, "scores": scores,
            "leaders": _leaders(teams, scores), "finished": row["finished"] is not None,
            "revision": last["revision"], "started": datetime.fromtimestamp(
                row["started"], timezone.utc).isoformat(timespec="seconds")}


def _lookup(db, target):
    if not target:
        return db.execute("SELECT * FROM jade_matches ORDER BY id DESC LIMIT 1").fetchone()
    if not target.startswith("m-") or len(target) > 16 or not target[2:].isdigit():
        raise ValueError("invalid match id")
    return db.execute("SELECT * FROM jade_matches WHERE id=?", (int(target[2:]),)).fetchone()


def read(db, target, value, offset):
    if not 0 <= offset < 10000 or value not in ("", "history", "clips"):
        return {"status": "refusé"}
    if value == "history":
        if target:
            return {"status": "refusé"}
        rows = db.execute("SELECT * FROM jade_matches ORDER BY id DESC LIMIT 5 OFFSET ?", (offset,)).fetchall()
        return redact_data({"status": "ok", "matches": [_summary(db, r) for r in rows[:4]],
                            "next_offset": offset + 4 if len(rows) > 4 else None})
    row = _lookup(db, target)
    if not row:
        return {"status": "introuvable"}
    condition = " AND cue!=''" if value == "clips" else ""
    rows = db.execute("SELECT * FROM jade_match_events WHERE game=?" + condition +
                      " ORDER BY revision DESC LIMIT 5 OFFSET ?", (row["id"], offset)).fetchall()
    history = []
    for r in rows[:4]:
        elapsed = max(0, round(r["at"] - row["started"]))
        event = {"revision": r["revision"], "seconds": elapsed, "kind": r["kind"],
                 "scores": json.loads(r["scores"]), "note": r["note"]}
        if r["cue"]:
            event.update(cue=r["cue"], suggested_clip_seconds=[max(0, elapsed - 10), elapsed + 4])
        history.append(event)
    return redact_data({"status": "ok", **_summary(db, row), "events": history[::-1],
                        "next_offset": offset + 4 if len(rows) > 4 else None,
                        "source": "annonces, sans capture ni vérification du jeu"})


def update(db, target, value, offset, now, source):
    data = json.loads(value)
    if not 0 <= offset < 10000 or not isinstance(data, dict):
        return {"status": "refusé"}
    if target == "new":
        if offset or set(data) - {"title", "teams", "scores"}:
            return {"status": "refusé"}
        title = _line(data.get("title"), 60)
        teams = data.get("teams")
        if not isinstance(teams, list) or not 2 <= len(teams) <= 6:
            return {"status": "refusé"}
        teams = [_line(name, 32) for name in teams]
        if len(set(name.casefold() for name in teams)) != len(teams):
            return {"status": "refusé"}
        scores = _totals(data.get("scores", [0] * len(teams)), teams)
        key = hashlib.sha256(source.encode()).hexdigest() if source else None
        existing = db.execute("SELECT * FROM jade_matches WHERE source=?", (key,)).fetchone()
        if existing:
            return {"status": "déjà_traité", "changed": False, "id": "m-" + str(existing["id"])}
        current = _lookup(db, "")
        if current and current["finished"] is None:
            return {"status": "partie_en_cours", "changed": False, **_summary(db, current)}
        ident = db.execute("INSERT INTO jade_matches(title,teams,started,source) VALUES (?,?,?,?)",
                           (title, json.dumps(teams), now, key)).lastrowid
        kind, note, cue, rev = "start", "", "", 0
    else:
        row = _lookup(db, target)
        if not row or row["finished"] is not None:
            return {"status": "partie_absente_ou_terminée"}
        ident, teams = row["id"], json.loads(row["teams"])
        last = _latest(db, ident)
        if last["revision"] != offset:
            return {"status": "score_modifié", "changed": False, **_summary(db, row)}
        kind = data.get("kind")
        if kind not in ("score", "correction", "moment", "finish") or set(data) - {"scores", "note", "kind"}:
            return {"status": "refusé"}
        before = json.loads(last["scores"])
        scores = _totals(data.get("scores", before), teams)
        note = _line(data.get("note"), 140) if data.get("note") else ""
        if kind == "moment" and (not note or scores != before):
            return {"status": "refusé"}
        if kind in ("score", "correction") and "scores" not in data:
            return {"status": "refusé"}
        if (kind != "finish" and before == scores and
                (kind != "moment" or (kind, note) == (last["kind"], last["note"]))):
            return {"status": "ok", "changed": False, **_summary(db, row)}
        cue, rev = _cue(kind, teams, before, scores), offset + 1
        if kind == "correction":
            # Keep the reported sequence but stop suggesting the corrected score as a clip.
            db.execute("UPDATE jade_match_events SET cue='' WHERE game=? AND revision=?",
                       (ident, offset))
        if kind == "finish":
            db.execute("UPDATE jade_matches SET finished=? WHERE id=?", (now, ident))
    db.execute("INSERT INTO jade_match_events VALUES (?,?,?,?,?,?,?)",
               (ident, rev, now, kind, json.dumps(scores), note, cue))
    return {"status": "ok", "changed": True, **_summary(db, _lookup(db, "m-" + str(ident))), "cue": cue}
