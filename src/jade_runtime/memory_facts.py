"""Conservative structured view over a bounded, already-retained memory page.

These are literal candidate claims, NOT verified facts or replacement rules.
No new database, model call, source text duplication or identity inference.
"""
from __future__ import annotations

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
    if result.get("status") != "ok":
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
