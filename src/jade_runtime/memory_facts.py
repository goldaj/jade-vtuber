"""Conservative structured view over a bounded, already-retained memory page.

These are literal candidate claims, NOT verified facts or replacement rules.
No new database, model call, source text duplication or identity inference.
The optional derived index records only exact literal candidate keys and source links.
"""
from __future__ import annotations

import hashlib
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
        INSERT INTO jade_preference_observations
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
        return result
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
    return result
