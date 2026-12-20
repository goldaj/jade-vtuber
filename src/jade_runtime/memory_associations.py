"""Bounded local associative retrieval, not a second store or model request.

Links are recomputed from currently retained records. Lexical/temporal evidence
is explicitly a hypothesis; only a matching verified source message proves a
shared recorded origin, never that two statements are true.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re
import unicodedata

from .memory_relevance import rank_memories, subject_text
from .provider_contracts import RecallBackend

_WORD = re.compile(r"[^\W_]{3,}", re.UNICODE)
_STOP = frozenset("""
avec dans pour mais elle vous nous leur leurs tout tous toute toutes avoir
quel quelle quelles quels cette ceci cela ceux celui celles comment pourquoi
quand est des une les que plus moins pas sur aux mon mes ton tes son ses
jade goldaj moi toi lui eux ici aussi etre tres bien fait faire peut peux
bonjour salut merci coucou alors donc encore maintenant vraiment toujours
souvenir souvenirs souviens rappelle rappel remember parle parler dit dire
propos sujet chose choses question reponse reponses conversation dialogue
histoire projet exemple savoir sais connais connu autre dernier derniere
premier premiere suite reprend reprends reprendre reprenons parlait
discutait discussion precedemment ensemble avait avais avons
""".split())
_OVERVIEW = re.compile(r"\b(?:que (?:sais|connais)[ -]tu de moi|"
                       r"quels? souvenirs? (?:as[ -]tu|gardes[ -]tu)|"
                       r"qu est ce que tu sais de moi|"
                       r"tu te souviens de moi|what do you remember about me)\b")
_ALLUSION = re.compile(r"\b(?:ce sujet|cette histoire|ce projet|ce truc|"
                      r"on en parlait|on en discutait|"
                      r"ce dont on parlait|ce dont nous parlions|"
                      r"notre (?:derniere )?conversation|"
                      r"la derniere fois|reprenons|reprends|"
                      r"et ensuite|et alors|et lui|et elle|et ca|et depuis|"
                      r"on en (?:est|etait) ou|ou en (?:est|etait)[ -]on|"
                      r"ou en (?:sommes|etions)[ -]nous|on (?:faisait|disait) quoi(?: deja)?|"
                      r"(?:on|tu) (?:continue|continues|reprend|reprends)(?: la dessus)?|"
                      r"la dessus|ca en est ou|qu en est[ -]il|a ce sujet|"
                      r"tu t en souviens|tu te rappelles)\b")
_CROSS = re.compile(r"\b(?:autre canal|autre salon|sur discord|sur twitch|"
                   r"sur mobile|sur le pc|ailleurs|derniere conversation)\b")
_SYNONYMS = {"anniversaire": ("naissance", "nee", "ne"),
             "naissance": ("anniversaire", "nee", "ne"),
             "age": ("naissance", "anniversaire"),
             "nee": ("naissance", "anniversaire")}


def _fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(c))


def keywords(text):
    """Ordered surface terms for SQLite; compare accent-folded tokens locally."""
    output = {}
    for word in _WORD.findall(str(text)[:4000]):
        folded = _fold(word)
        if folded not in _STOP:
            output.setdefault(folded, word.casefold())
    return output


def _query(words):
    result = []
    for word in words:
        if len(result) >= 8 or len(" ".join([*result, word])) > 120:
            break
        result.append(word)
    return " ".join(result)


@dataclass(frozen=True)
class RecallPlan:
    query: str
    overview: bool = False
    allusive: bool = False
    cross_scope: bool = False


def plan_recall(question, fragments=()):
    normalized = _fold(question.replace("’", " ").replace("'", " "))
    overview = bool(_OVERVIEW.search(normalized))
    allusive = bool(_ALLUSION.search(normalized))
    cross_scope = bool(_CROSS.search(normalized))
    words = keywords(question)
    if allusive:
        # Keep the original accents in remaining subject terms.
        subject = keywords(_ALLUSION.sub(" ", normalized))
        words = {key: value for key, value in words.items() if key in subject}
    # An explicit allusion may reuse the latest verified conversation topic,
    # never arbitrary other-account session history.
    if allusive and len(words) < 3:
        for i, fragment in enumerate(fragments[:4]):
            if i == 2 and words:
                break
            for key, word in keywords(fragment).items():
                words.setdefault(key, word)
                if len(words) >= 8:
                    break
            if len(words) >= 8:
                break
    return RecallPlan("" if overview else _query(words.values()), overview,
                      allusive, cross_scope)


def _candidate_terms(item):
    return set(keywords(subject_text(item)[:1000] + " " +
                        str(item.get("significance", ""))[:280]))


def _query_terms(query):
    words = set(keywords(query))
    return words | {synonym for word in words for synonym in _SYNONYMS.get(word, ())}


def direct_candidates(items, plan, *, limit=6):
    if plan.overview:
        return items[:limit]
    wanted = _query_terms(plan.query)
    if not wanted:
        return []
    exact = [item for item in items if wanted & _candidate_terms(item)]
    # Preserve the existing ranker's importance/recency preferences once the
    # lexical eligibility check has eliminated substring-only false positives.
    return rank_memories(exact, plan.query, limit=limit)


def _message_ref(item):
    mid, account = item.get("source_message_id"), item.get("source_account_id")
    if not mid or not account or re.fullmatch(r"discord-voice-\d+", str(mid)):
        return None  # Historical per-process counters are ambiguous.
    raw = item.get("source_platform")
    platform = {"mobile": "microphone", "discord_voice": "discord"}.get(raw, raw)
    return platform, account, item.get("scope"), mid


def _nearby(a, b):
    try:
        x = datetime.fromisoformat(a["created_at"])
        y = datetime.fromisoformat(b["created_at"])
        return x.tzinfo is not None and y.tzinfo is not None and abs((x-y).total_seconds()) <= 7*86400
    except (ValueError, KeyError, TypeError):
        return False


def expand_associations(store: RecallBackend, seeds, plan, *, limit=4, resumed=False):
    if not 0 <= limit <= 4:
        raise ValueError("invalid association limit")
    if not limit or plan.overview or (not plan.query and not resumed):
        return []
    known = {item["id"] for item in seeds}
    query_terms = _query_terms(plan.query)
    scored = {}
    # One hop, at most two seeds and two bounded local lookups per seed.
    for seed in seeds[:2]:
        if not resumed and not (_candidate_terms(seed) & query_terms):
            continue
        surface = keywords(subject_text(seed)[:1000] + " " +
                           str(seed.get("significance", ""))[:280])
        extra = [(key, word) for key, word in surface.items() if key not in query_terms]
        extra.sort(key=lambda pair: (-len(pair[0]), pair[0]))
        lookup = _query(surface.values()) if resumed else _query(word for _, word in extra[:3])
        # A summary and its original conversation need not use the same
        # vocabulary. Prefer the actual message link to lexical guesses.
        by_message = getattr(store, "same_source_memories", None)
        ref = _message_ref(seed)
        candidates = by_message(seed) if callable(by_message) and ref else []
        if lookup:
            candidates.extend(store.search_global(query=lookup, limit=12,
                                                  include_source_message_id=True)["items"])
        for item in candidates:
            ident = item["id"]
            if ident in known:
                continue
            shared = _candidate_terms(seed) & _candidate_terms(item)
            additional = shared - query_terms
            common = ref is not None and ref == _message_ref(item)
            same_person = bool(seed.get("source_person_id") and
                               seed["source_person_id"] == item.get("source_person_id"))
            # For a platform-only resumption, recover the original turn plus
            # strongly linked notes, never guesses based on recency alone.
            if resumed and (not same_person or item["kind"] == "conversation"
                            or (not common and len(shared) < 2)):
                continue
            temporal = same_person and _nearby(seed, item)
            if not (common or (additional and len(shared) >= 2)
                    or (temporal and any(len(x) >= 7 for x in additional))):
                continue
            relation = ("origine de message commune" if common else
                        "termes partagés et proximité d'enregistrement" if temporal else
                        "termes partagés")
            copy = dict(item)
            copy["association"] = {"seed_id": seed["id"], "relation": relation,
                                   "status": "origine vérifiée" if common else "hypothèse",
                                   "terms": sorted(shared)[:5]}
            score = (int(common), len(additional), len(shared), int(temporal))
            if ident not in scored or score > scored[ident][0]:
                scored[ident] = (score, copy)
    return [pair[1] for _, pair in sorted(scored.items(),
            key=lambda item: (item[1][0], item[0]), reverse=True)[:limit]]


def _resume_hint(store, key, question, plan):
    """Prefer one linked turn over incidental occurrences of a platform name."""
    if not (key and plan.allusive and hasattr(store, "thread_turns")):
        return None
    from .conversation_resume import SOURCES
    source = re.search(r"\b(?:sur|via|depuis|dans)(?: le| mon| notre| la)? "
                       r"(discord|twitch|mobile|telephone|pc)\b", _fold(question))
    if not source:
        return None
    name = source[1]
    platforms = SOURCES[{"telephone": "mobile", "pc": "microphone"}.get(name, name)]
    # An explicit subject wins over a generic continuation request.
    terms = set(keywords(plan.query)) - {name, "depuis", "via", "notre", "canal",
                                         "salon", "vocal", "voix", "ecrit", "texte"}
    if terms:
        return None
    if name == "discord":
        if re.search(r"\b(?:vocal|voix)\b", _fold(question)):
            platforms = SOURCES["discord_voice"]
        elif re.search(r"\b(?:texte|ecrit)\b", _fold(question)):
            platforms = SOURCES["discord_text"]
    rows = store.thread_turns(key, platforms=platforms, limit=1)
    if not rows:
        return []
    ref = "turn:" + str(rows[0]["id"])
    return store.search_global(query="", kind="conversation", _context_ids=[ref],
                               limit=1, include_source_message_id=True)["items"]


def retrieve(store: RecallBackend, question, key, scope, *, selection=None, topic=()):
    """All database work in one bounded worker; no cached links can resurrect data."""
    # An explicit subject must not inherit unrelated terms from the last turn.
    plan = RecallPlan(_query(topic)) if topic else plan_recall(question)
    hint = _resume_hint(store, key, question, plan)
    if hint is not None:
        # No such thread means no arbitrary fallback to the current channel.
        plan = RecallPlan("", allusive=True, cross_scope=True)
    elif plan.allusive and key is not None:
        fragments = store.recent_topic_fragments(key, scope, cross_scope=plan.cross_scope)
        plan = plan_recall(question, fragments)
    items = (store.search_global(query=plan.query, limit=12,
                                include_source_message_id=True)["items"]
             if plan.query or plan.overview else [])
    direct = hint if hint is not None else direct_candidates(items, plan)
    if selection and hint is None:
        direct = selection.enrich(direct, plan, question)
    elif hint and selection:
        direct = selection.order(direct, "")
    related = expand_associations(store, direct, plan, resumed=hint is not None,
                                  limit=2 if hint is not None else min(4, 8-len(direct)))
    autobiography = store.search_global(query="", level="3", kind="core_self", limit=6)["items"]
    # Preserve the accepted relationship anchor on a greeting. Only the
    # verified interlocutor's relationships are seeded this way; the global
    # search tool and explicit queries remain global.
    relationships = (store.relationship_anchors(key) if key is not None
                     and not plan.query and not plan.overview else [])
    anchors = [*relationships, *autobiography]
    if selection:
        related = selection.order(related, plan.query)
        # Preserve the first relationship anchor at the start of a conversation.
        anchors = [*selection.order(relationships, plan.query),
                   *selection.order(autobiography, plan.query)]
    live_ids = store.retained_memory_ids([item["id"] for item in [*direct, *related, *anchors]])
    # Recheck retention/erasure even for matches found by the optional local index.
    return ([x for x in direct if x["id"] in live_ids],
            [x for x in related if x["id"] in live_ids and x["association"]["seed_id"] in live_ids],
            [x for x in anchors if x["id"] in live_ids])
