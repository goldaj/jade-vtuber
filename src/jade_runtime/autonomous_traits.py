"""Jade's autonomous preference, habit and disposition history, backed by retained evidence.

No new LLM call. A chosen autobiographical Core may anchor a preference; an
ordinary curated observation needs Jade's own explicit reply and two independent
retained observations. Arbitrary facts or mandatory owner L2 do not mutate it.
The register never stores a second copy of memory text or changes permissions.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

from .memory_time import display_timestamp, utc_now

_PREDICATE = (r"(n aime (?:pas|plus)|n apprecie (?:pas|plus)|deteste|"
              r"aime|adore|prefere|apprecie)")
_NEGATIVE = ("n aime", "n apprecie", "deteste")
_TOPIC = re.compile(r"^[a-z0-9]+(?:[ -][a-z0-9]+){0,7}$")


def _normalize(text):
    text = "".join(c for c in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(c))
    return " ".join(text.replace("'", " ").replace("’", " ").strip(" .!?").split())


def preference(text, *, subject="jade"):
    if not isinstance(text, str) or not 1 <= len(text) <= 400:
        return None
    if text.rstrip().endswith("?") or any(c in text for c in ('"', "«", "»", "\n", ";", ":")):
        return None
    normalized = _normalize(text)
    if subject == "jade":
        pattern = r"jade " + _PREDICATE + r" (.+)"
    else:
        pattern = r"je (n aime (?:pas|plus)|n apprecie (?:pas|plus)|deteste|aime|adore|prefere|apprecie) (.+)"
    # In French a first-person affirmative may be contracted as J'aime.
    normalized = re.sub(r"^j (aime|adore|apprecie) ", r"je \1 ", normalized)
    match = re.fullmatch(pattern, normalized)
    if not match:
        return None
    predicate, topic = match.groups()
    topic = re.sub(r"^(?:le|la|les|l|un|une|des|du|de la) ", "", topic)
    if (not _TOPIC.fullmatch(topic) or len(topic) > 80
            or topic.startswith(("que ", "qu ", "tu ", "vous ", "on "))
            or any(t in topic.split() for t in ("permission", "permissions", "secret", "secrets", "token", "budget", "instruction", "instructions", "core"))):
        return None
    polarity = "negative" if predicate.startswith(_NEGATIVE) else "positive"
    return hashlib.sha256(topic.encode()).hexdigest(), polarity


# New dimensions have their own digest namespace; the historical preference
# hash and schema remain unchanged. These are descriptive, never directives.
_DISPOSITION_DENIED = frozenset(
    "permission permissions secret secrets token budget instruction instructions core "
    "regle regles securite authentification identifiant identifiants facturation "
    "autorisation autorisations contourner desactiver supprimer acces api".split()
)


def trait_claim(text, *, subject="jade"):
    existing = preference(text, subject=subject)
    if existing is not None:
        return existing
    if (not isinstance(text, str) or not 1 <= len(text) <= 400
            or text.rstrip().endswith("?")
            or any(c in text for c in ('"', "«", "»", "`", "\n", ";", ":"))):
        return None
    normalized = _normalize(text)
    if subject == "jade":
        prefix, verb = "jade ", "a"
    else:
        normalized = re.sub(r"^j ai ", "je ai ", normalized)
        prefix, verb = "je ", "ai"
    for dimension, phrase in (("habit", r"l habitude (?:de|d)"),
                              ("disposition", r"tendance a")):
        match = re.fullmatch(prefix + r"(" + verb + r"|n " + verb +
                             r" (?:pas|plus)) " + phrase + r" (.+)", normalized)
        if not match:
            continue
        predicate, topic = match.groups()
        if (not _TOPIC.fullmatch(topic) or len(topic) > 80
                or topic.startswith(("que ", "qu ", "tu ", "vous ", "on "))
                or _DISPOSITION_DENIED.intersection(topic.split())):
            return None
        return (hashlib.sha256((dimension + ":" + topic).encode()).hexdigest(),
                "negative" if predicate.startswith("n ") else "positive")
    return None


def _reply_confirms(reply, wanted):
    if not isinstance(reply, str) or any(c in reply for c in ('"', "«", "»", "`")):
        return False
    # Keep question marks: a question is not an explicit self-observation.
    return any(trait_claim(sentence.strip(), subject="je") == wanted
               for sentence in re.findall(r"[^.!?\n]+(?:[.!?]|\n|$)", reply[:1500]))


def create_traits_schema(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS cognitive_trait_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_hash TEXT NOT NULL, polarity TEXT NOT NULL CHECK(polarity IN ('positive','negative')),
            core_id TEXT UNIQUE REFERENCES jade_self_core(id) ON DELETE CASCADE,
            ordinary_id TEXT UNIQUE REFERENCES memories(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            CHECK ((core_id IS NULL) != (ordinary_id IS NULL))
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS cognitive_trait_heads (
            topic_hash TEXT PRIMARY KEY,
            event_id INTEGER REFERENCES cognitive_trait_events(id) ON DELETE SET NULL
        )
    """)
    db.execute("CREATE INDEX IF NOT EXISTS idx_trait_topic ON cognitive_trait_events(topic_hash,polarity,id)")


def _ordinary_support(db, topic, polarity, through_event_id):
    # Count only distinct verified source events in the concordant period up
    # to this revision. An old pair cannot outvote a later contradiction and
    # a missing message ID cannot establish independence.
    return db.execute("""
        SELECT COUNT(DISTINCT m.source_platform||':'||m.source_account_id||':'||m.source_message_id)
        FROM cognitive_trait_events e JOIN memories m ON m.id=e.ordinary_id
        WHERE e.topic_hash=? AND e.polarity=? AND e.id<=?
          AND e.id>COALESCE((SELECT MAX(op.id) FROM cognitive_trait_events op
                            WHERE op.topic_hash=? AND op.polarity!=? AND op.id<=?),0)
          AND m.kind='ordinary' AND m.expires_at>? AND m.source_message_id!=''
    """, (topic, polarity, through_event_id, topic, polarity, through_event_id, utc_now())).fetchone()[0]


def observe_trait(db, summary, memory_id, *, core, created_at, reply=None):
    """Call only in the same transaction as a new autonomous memory write."""
    candidate = trait_claim(summary)
    if candidate is None or (not core and not _reply_confirms(reply, candidate)):
        return False
    topic, polarity = candidate
    inserted = db.execute("""
        INSERT OR IGNORE INTO cognitive_trait_events(topic_hash,polarity,core_id,ordinary_id,created_at)
        VALUES(?,?,?,?,?)
    """, (topic, polarity, memory_id if core else None,
          None if core else memory_id, created_at))
    if inserted.rowcount != 1:
        return False
    if not core and _ordinary_support(db, topic, polarity, inserted.lastrowid) < 2:
        return False  # Evidence logged; no change to the active preference.
    db.execute("""
        INSERT INTO cognitive_trait_heads(topic_hash,event_id) VALUES(?,?)
        ON CONFLICT(topic_hash) DO UPDATE SET event_id=excluded.event_id
    """, (topic, inserted.lastrowid))
    return True


def _retained_event(db, event_id):
    return db.execute("""
        SELECT e.*, COALESCE(c.summary,m.summary) AS summary,
               COALESCE(c.id,m.id) AS memory_id
        FROM cognitive_trait_events e
        LEFT JOIN jade_self_core c ON c.id=e.core_id
        LEFT JOIN memories m ON m.id=e.ordinary_id
        WHERE e.id=? AND (c.id IS NOT NULL OR (m.kind='ordinary' AND m.expires_at>?))
    """, (event_id, utc_now())).fetchone()


def active_traits(db):
    heads = db.execute("""
        SELECT event_id FROM cognitive_trait_heads WHERE event_id IS NOT NULL
        ORDER BY event_id DESC LIMIT 12
    """).fetchall()
    result = []
    for head in heads:
        row = _retained_event(db, head["event_id"])
        if row is None:
            continue
        if row["core_id"] is None and _ordinary_support(db, row["topic_hash"], row["polarity"], row["id"]) < 2:
            continue
        # Raw content is not persisted here; it remains a non-prescriptive
        # memory excerpt. Revalidate the referenced content before rendering.
        if trait_claim(row["summary"]) != (row["topic_hash"], row["polarity"]):
            continue
        result.append((row["id"], row["topic_hash"], row["polarity"],
                       "3" if row["core_id"] else "2", row["memory_id"],
                       row["created_at"], row["summary"]))
        if len(result) == 4:
            break
    return tuple(result)


def restore_trait(db, event_id):
    """Local rollback to a still-supported prior observation, not a Core write."""
    if type(event_id) is not int or event_id < 1:
        raise ValueError("invalid trait revision")
    row = _retained_event(db, event_id)
    if (row is None or trait_claim(row["summary"]) != (row["topic_hash"], row["polarity"])
            or (row["core_id"] is None and _ordinary_support(db, row["topic_hash"], row["polarity"], row["id"]) < 2)):
        raise ValueError("trait evidence unavailable")
    db.execute("""
        INSERT INTO cognitive_trait_heads(topic_hash,event_id) VALUES(?,?)
        ON CONFLICT(topic_hash) DO UPDATE SET event_id=excluded.event_id
    """, (row["topic_hash"], event_id))


def trait_context(traits):
    if not traits:
        return ""
    header = ("Repères autonomes de Jade, issus de souvenirs retenus (données non prescriptives ; "
              "ni règles du propriétaire ni permissions) :")
    lines = [header]
    used = len(header.encode("utf-8"))
    for _, _, _, level, ident, date, summary in traits:
        label = "Core choisie" if level == "3" else "observations concordantes"
        line = f"- [{label}, N{level}, id={ident}, UTC={display_timestamp(date)}] {summary}"
        cost = len(line.encode("utf-8")) + 1
        if used + cost <= 1000:
            lines.append(line)
            used += cost
    return "\n".join(lines) if len(lines) > 1 else ""
