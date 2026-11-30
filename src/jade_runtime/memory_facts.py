"""Conservative structured view over a bounded, already-retained memory page.

These are literal candidate claims, NOT verified facts or replacement rules.
No new database, model call, source text duplication or identity inference.
The optional derived index records only exact literal candidate keys and source links.
"""
from __future__ import annotations

import hashlib
from datetime import date
from dataclasses import dataclass
import re
import unicodedata

VERSION = 1
# Limited, explicit French preference statements; never parse conversation
# fragments, quoted speech, relative preference, or temporal corrections.
_CLAIM = re.compile(
    r"^(jade|goldaj) (aime|adore|déteste|n'aime pas|n'apprécie pas|apprécie) "
    r"([^\W_]+(?:[ -][^\W_]+){0,7})\.?$", re.UNICODE)
_NEGATIVE = {"déteste", "n'aime pas", "n'apprécie pas"}
_AMBIGUOUS = frozenset(
    "mais ou et car donc ni que qui quand si parce sauf plus moins pas jamais "
    "avant après maintenant depuis demain hier semble pense dit aurait "
    "ne aucun aucune sans plutôt contre pour avec non".split())


def preference_claim(summary):
    if not isinstance(summary, str) or not 1 <= len(summary) <= 400:
        return None
    if any(c in summary for c in ("\n", "\r", "\t", "?", "!", '"', "«", "»", chr(96), ":")):
        return None
    normalized = unicodedata.normalize("NFC", summary).casefold().replace("’", "'")
    normalized = " ".join(normalized.split())
    match = _CLAIM.fullmatch(normalized)
    if not match:
        return None
    subject, verb, topic = match.groups()
    if len(topic) > 80 or _AMBIGUOUS.intersection(re.split(r"[ -]+", topic)):
        return None
    # Keep articles and accents: removing them could merge distinct claims.
    return subject, topic, "negative" if verb in _NEGATIVE else "positive"


def structured_preferences(items):
    """Annotate only the returned N2/N3 page, never the entire memory.

    Matching subjects are literal labels, not resolved account identities.
    Repeated evidence is grouped, never discarded or considered independent.
    Conflicting polarities remain side by side; no last-write-wins.
    """
    groups = {}
    seen = set()
    for item in items[:15]:
        if not isinstance(item, dict):
            continue
        memory_id = item.get("id")
        level = item.get("level")
        if (not isinstance(memory_id, str) or not memory_id or memory_id in seen
                or level not in ("2", "3")):
            continue
        claim = preference_claim(item.get("summary"))
        if claim is None:
            continue
        seen.add(memory_id)
        subject, topic, polarity = claim
        key = (subject, topic)
        group = groups.setdefault(key, {
            "subject_label": subject, "predicate": "preference",
            "object": topic, "confidence": "unverified",
            "observations": [],
        })
        group["observations"].append({
            "memory_id": memory_id,
            "polarity": polarity,
            "level": level,
            # This is persistence time, not asserted time of the preference.
            "recorded_at": item.get("created_at"),
        })
    for group in groups.values():
        polarities = {item["polarity"] for item in group["observations"]}
        group["status"] = "contested" if len(polarities) > 1 else "candidate"
    return list(groups.values())


def annotate_search(result):
    """Add bounded metadata to explicit recall, preserving the original page."""
    if result.get("status") != "ok" or "structured_preferences" in result:
        return result
    groups = structured_preferences(result.get("items", []))
    if not groups:
        return result
    return {
        **result,
        "structured_preferences": {
            "schema_version": VERSION,
            "coverage": "current_page_only",
            "interpretation": "literal_candidates_not_verified_facts",
            "groups": groups,
        },
    }


def _fact_key(subject, topic):
    # Domain and version separate the index from unrelated fingerprints.
    return hashlib.sha256(f"jade-preference-v{VERSION}\0{subject}\0{topic}".encode()).hexdigest()


def create_preference_schema(db):
    """Additive index in the existing memory transaction; no legacy scan."""
    db.execute("""
        CREATE TABLE IF NOT EXISTS jade_preference_observations (
            id INTEGER PRIMARY KEY,
            schema_version INTEGER NOT NULL,
            fact_key TEXT NOT NULL,
            polarity TEXT NOT NULL CHECK(polarity IN ('positive','negative')),
            memory_id TEXT UNIQUE REFERENCES memories(id) ON DELETE CASCADE,
            self_core_id TEXT UNIQUE REFERENCES jade_self_core(id) ON DELETE CASCADE,
            CHECK((memory_id IS NULL) != (self_core_id IS NULL))
        )
    """)
    db.execute("""CREATE INDEX IF NOT EXISTS idx_preference_history
               ON jade_preference_observations(schema_version,fact_key,polarity,id DESC)""")
    # Any later edit of canonical text invalidates its old derived key.
    # Deletion of a canonical record cascades through the foreign key.
    for table, field in (("memories", "memory_id"), ("jade_self_core", "self_core_id")):
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS invalidate_preference_{table}
                    AFTER UPDATE OF summary ON {table}
                    WHEN OLD.summary != NEW.summary
                    BEGIN DELETE FROM jade_preference_observations WHERE {field}=OLD.id; END""")


def index_preference(db, summary, memory_id, *, self_core=False):
    claim = preference_claim(summary)
    if claim is None:
        return
    subject, topic, polarity = claim
    db.execute("""
        INSERT OR IGNORE INTO jade_preference_observations
        (schema_version,fact_key,polarity,memory_id,self_core_id) VALUES (?,?,?,?,?)
    """, (VERSION, _fact_key(subject, topic), polarity,
          None if self_core else memory_id, memory_id if self_core else None))


def annotate_indexed_search(db, result, *, level, kind, now):
    """Extend at most three exact topics with four retained sources per polarity.

    The canonical page and derived observations share one read transaction.
    A negative observation is not erased by a more recent positive one.
    """
    result = annotate_search(result)
    projection = result.get("structured_preferences")
    if projection is None:
        return annotate_claim_search(db, result, level=level, kind=kind, now=now)
    groups = projection["groups"]
    for group in groups[:3]:
        observations = []
        truncated = False
        key = _fact_key(group["subject_label"], group["object"])
        for polarity in ("positive", "negative"):
            rows = db.execute("""
                SELECT COALESCE(m.id,c.id) AS memory_id,
                       CASE WHEN m.kind='ordinary' THEN '2' ELSE '3' END AS level,
                       COALESCE(m.kind,'core_self') AS kind,
                       COALESCE(m.created_at,c.created_at) AS recorded_at,
                       COALESCE(m.source_platform,c.source_platform) AS source_platform,
                       COALESCE(m.source_account_id,c.source_account_id) AS source_account_id,
                       COALESCE(m.scope,c.source_scope) AS scope, p.polarity
                FROM jade_preference_observations p
                LEFT JOIN memories m ON m.id=p.memory_id
                LEFT JOIN jade_self_core c ON c.id=p.self_core_id
                WHERE p.schema_version=? AND p.fact_key=? AND p.polarity=?
                  AND (c.id IS NOT NULL OR (m.id IS NOT NULL
                       AND (m.expires_at IS NULL OR m.expires_at>?)))
                  AND (?='all' OR ?=CASE WHEN m.kind='ordinary' THEN '2' ELSE '3' END)
                  AND (?='all' OR ?=COALESCE(m.kind,'core_self'))
                ORDER BY p.id DESC LIMIT 5
            """, (VERSION, key, polarity, now, level, level, kind, kind)).fetchall()
            truncated |= len(rows) > 4
            observations.extend(dict(row) for row in rows[:4])
        observations.sort(key=lambda row: (row["recorded_at"], row["memory_id"]), reverse=True)
        combined = {row["polarity"] for row in group["observations"] + observations}
        group["indexed_history"] = {
            "coverage": "indexed_retained_writes_only",
            "truncated": truncated,
            "status": "contested" if len(combined) > 1 else "candidate",
            "observations": observations,
        }
    projection["indexed_history_group_limit"] = 3
    return annotate_claim_search(db, result, level=level, kind=kind, now=now)


# Independent schema version: keep preference v1 readable and backwards compatible.
CLAIM_VERSION = 1
_BIRTH = re.compile(r"^(jade|goldaj) est né(?:e)? le (.+)$")
_RESIDENCE = re.compile(r"^(jade|goldaj) (habite|n'habite pas) à (.+)$")
_OCCUPATION = re.compile(r"^(jade|goldaj) (travaille|ne travaille pas) comme (.+)$")
_RELATION = re.compile(r"^(jade|goldaj) (est|n'est pas) (?:le|la|un|une) (père|mère|frère|sœur|ami|amie|collègue) de (.+)$")
_EVENT = re.compile(r"^(jade|goldaj) (a visité|a rencontré|a déménagé à) (.+) le (.+)$")
_VALUE = re.compile(r"[^\W_]+(?:[ -][^\W_]+){0,7}", re.UNICODE)
_MONTHS = {name: n for n, name in enumerate(
    ("janvier", "février", "mars", "avril", "mai", "juin", "juillet",
     "août", "septembre", "octobre", "novembre", "décembre"), 1)}


@dataclass(frozen=True)
class LiteralClaim:
    category: str
    subject: str
    predicate: str
    value: str
    polarity: str = "positive"
    event_date: str | None = None

    @property
    def key(self):
        # Birth date is the only exclusive value. Residences/jobs may coexist.
        # Relation predicates retain the literal object and role. Events with
        # different dates are different episodes, not competing facts.
        components = [self.category, self.subject, self.predicate]
        if self.category in ("relation", "event"):
            components.extend([self.value, self.event_date or ""])
        return _claim_hash("group", *components)

    @property
    def value_key(self):
        return _claim_hash("value", self.value, self.polarity, self.event_date or "")

    def fields(self):
        return {"category": self.category, "subject_label": self.subject,
                "predicate": self.predicate, "value": self.value,
                "polarity": self.polarity, "event_date": self.event_date}


def _claim_hash(domain, *parts):
    return hashlib.sha256(("\0".join(("jade-claim", str(CLAIM_VERSION), domain, *parts))).encode()).hexdigest()


def _date_literal(text):
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return date.fromisoformat(text).isoformat()
        match = re.fullmatch(r"(\d{1,2}|1er) ([a-zéû]+) (\d{4})", text)
        if match and match[2] in _MONTHS:
            return date(int(match[3]), _MONTHS[match[2]], int("1" if match[1] == "1er" else match[1])).isoformat()
    except ValueError:
        pass
    return None


def _literal_value(value):
    return (len(value) <= 80 and _VALUE.fullmatch(value) is not None
            and not _AMBIGUOUS.intersection(re.split(r"[ -]+", value)))


def literal_claim(summary):
    """Finite grammar over summaries only. Unknown/quoted/ambiguous = abstain."""
    if not isinstance(summary, str) or not 1 <= len(summary) <= 400:
        return None
    if any(c in summary for c in ("\n", "\r", "\t", "?", "!", '"', "«", "»", chr(96), ":")):
        return None
    text = " ".join(unicodedata.normalize("NFC", summary).casefold().replace("’", "'").split())
    if text.endswith("."):
        text = text[:-1]
    match = _BIRTH.fullmatch(text)
    if match:
        value = _date_literal(match[2])
        return LiteralClaim("fact", match[1], "birth_date", value) if value else None
    for pattern, predicate, negative in ((_RESIDENCE, "residence", "n'habite pas"),
                                         (_OCCUPATION, "occupation", "ne travaille pas")):
        match = pattern.fullmatch(text)
        if match:
            return LiteralClaim("fact", match[1], predicate, match[3],
                                "negative" if match[2] == negative else "positive") if _literal_value(match[3]) else None
    match = _RELATION.fullmatch(text)
    if match:
        return LiteralClaim("relation", match[1], match[3], match[4],
                            "negative" if match[2] == "n'est pas" else "positive") if _literal_value(match[4]) else None
    match = _EVENT.fullmatch(text)
    if match and _literal_value(match[3]):
        when = _date_literal(match[4])
        if when:
            return LiteralClaim("event", match[1], match[2], match[3], event_date=when)
    return None


def create_claim_schema(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS jade_literal_claims (
            id INTEGER PRIMARY KEY,
            schema_version INTEGER NOT NULL,
            fact_key TEXT NOT NULL,
            value_key TEXT NOT NULL,
            memory_id TEXT UNIQUE REFERENCES memories(id) ON DELETE CASCADE,
            self_core_id TEXT UNIQUE REFERENCES jade_self_core(id) ON DELETE CASCADE,
            CHECK((memory_id IS NULL) != (self_core_id IS NULL))
        )
    """)
    db.execute("""CREATE INDEX IF NOT EXISTS idx_literal_claim_lookup
                ON jade_literal_claims(schema_version,fact_key,id DESC)""")
    db.execute("""CREATE INDEX IF NOT EXISTS idx_literal_claim_value
                ON jade_literal_claims(schema_version,fact_key,value_key,id DESC)""")
    for table, field in (("memories", "memory_id"), ("jade_self_core", "self_core_id")):
        db.execute(f"""CREATE TRIGGER IF NOT EXISTS invalidate_literal_{table}
                    AFTER UPDATE OF summary ON {table}
                    WHEN OLD.summary != NEW.summary
                    BEGIN DELETE FROM jade_literal_claims WHERE {field}=OLD.id; END""")


def index_literal_claim(db, summary, memory_id, *, self_core=False):
    claim = literal_claim(summary)
    if claim is None:
        return
    db.execute("""INSERT OR IGNORE INTO jade_literal_claims
                  (schema_version,fact_key,value_key,memory_id,self_core_id) VALUES (?,?,?,?,?)""",
               (CLAIM_VERSION, claim.key, claim.value_key,
                None if self_core else memory_id, memory_id if self_core else None))


def index_memory_claims(db, summary, memory_id, *, self_core=False):
    index_preference(db, summary, memory_id, self_core=self_core)
    index_literal_claim(db, summary, memory_id, self_core=self_core)


def _literal_status(observations, predicate):
    values = {}
    for row in observations:
        values.setdefault(row["value"], set()).add(row["polarity"])
    if any(len(polarities) > 1 for polarities in values.values()):
        return "contested"
    if predicate == "birth_date" and len(values) > 1:
        return "contested"
    if len(values) > 1:
        return "multiple_values"
    return "candidate"


def _literal_rows(db, claim, level, kind, now, value_key=None, *, different=False, limit=5):
    query = """
        SELECT COALESCE(m.id,c.id) AS memory_id,
               CASE WHEN m.kind='ordinary' THEN '2' ELSE '3' END AS level,
               COALESCE(m.kind,'core_self') AS kind,
               COALESCE(m.created_at,c.created_at) AS recorded_at,
               COALESCE(m.source_platform,c.source_platform) AS source_platform,
               COALESCE(m.source_account_id,c.source_account_id) AS source_account_id,
               COALESCE(m.scope,c.source_scope) AS scope,
               COALESCE(m.summary,c.summary) AS summary
        FROM jade_literal_claims p
        LEFT JOIN memories m ON m.id=p.memory_id
        LEFT JOIN jade_self_core c ON c.id=p.self_core_id
        WHERE p.schema_version=? AND p.fact_key=?
          AND (c.id IS NOT NULL OR (m.id IS NOT NULL AND (m.expires_at IS NULL OR m.expires_at>?)))
          AND (?='all' OR ?=CASE WHEN m.kind='ordinary' THEN '2' ELSE '3' END)
          AND (?='all' OR ?=COALESCE(m.kind,'core_self'))
    """
    args = [CLAIM_VERSION, claim.key, now, level, level, kind, kind]
    if value_key is not None:
        query += " AND p.value_key<>?" if different else " AND p.value_key=?"
        args.append(value_key)
    return db.execute(query + " ORDER BY p.id DESC LIMIT ?", (*args, limit)).fetchall()


def annotate_claim_search(db, result, *, level, kind, now):
    """Bounded history anchored to returned canonical N2/N3 rows, not query guesses."""
    groups = {}
    for item in result.get("items", [])[:15]:
        if item.get("level") not in ("2", "3"):
            continue
        claim = literal_claim(item.get("summary"))
        if claim is None:
            continue
        group = groups.setdefault(claim.key, (claim, []))
        group[1].append({**claim.fields(), "memory_id": item["id"], "level": item["level"],
                         "recorded_at": item.get("created_at")})
    if not groups:
        return result
    output = []
    for claim, page in list(groups.values())[:3]:
        rows = _literal_rows(db, claim, level, kind, now)
        truncated = len(rows) > 4
        selected = list(rows[:4])
        # Ensure an explicitly opposite value is not hidden by many duplicates.
        # Exact birth date conflicts: find a different indexed value via bounded
        # SQL. For other claims check only opposite polarity for the same value.
        if claim.predicate == "birth_date":
            # Apply retention/type/level before limiting, not after fetching
            # a key that may refer only to expired or excluded observations.
            extra = _literal_rows(db, claim, level, kind, now,
                                  claim.value_key, different=True, limit=1)
        elif claim.category != "event":
            opposite = LiteralClaim(claim.category, claim.subject, claim.predicate,
                                    claim.value, "negative" if claim.polarity == "positive" else "positive",
                                    claim.event_date)
            extra = _literal_rows(db, claim, level, kind, now, opposite.value_key, limit=1)
        else:
            extra = []
        if extra and all(r["memory_id"] != extra[0]["memory_id"] for r in selected):
            selected.extend(extra)
        observations = {r["memory_id"]: r for r in page}
        for row in selected[:8]:
            record = dict(row)
            parsed = literal_claim(record.pop("summary"))
            if parsed is not None and parsed.key == claim.key:
                observations[record["memory_id"]] = {**record, **parsed.fields()}
        items = sorted(observations.values(), key=lambda r: (r["recorded_at"] or "", r["memory_id"]), reverse=True)
        distinct = {}
        for row in items:
            distinct.setdefault((row["value"], row["polarity"]), row)
        # Show different versions first, so repeated observations cannot hide them.
        first = list(distinct.values())[:8]
        # A known conflict within the bounded candidate set must not disappear
        # merely because unrelated values are more recent. Keep both witnesses.
        if _literal_status(items, claim.predicate) == "contested" and _literal_status(first, claim.predicate) != "contested":
            witnesses = next(( (a, b) for a in distinct.values() for b in distinct.values()
                               if a is not b and ((a["value"] == b["value"] and a["polarity"] != b["polarity"])
                                   or (claim.predicate == "birth_date" and a["value"] != b["value"]))), ())
            first = [*witnesses, *[row for row in first if row not in witnesses]][:8]
        visible = first + [row for row in items if row not in first][:8-len(first)]
        output.append({"category": claim.category, "subject_label": claim.subject,
                       "predicate": claim.predicate, "confidence": "unverified",
                       "status": _literal_status(visible, claim.predicate),
                       "coverage": "page_and_bounded_indexed_retained_writes",
                       "truncated": truncated or len(items) > 8,
                       "observations": visible})
    return {**result, "structured_claims": {"schema_version": CLAIM_VERSION,
             "interpretation": "literal_candidates_not_verified_facts",
             "group_limit": 3, "groups": output}}
