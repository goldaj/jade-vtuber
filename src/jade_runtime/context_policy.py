"""Whole-rule selection and progressive tool documentation, never authorization."""
from __future__ import annotations

import re
import unicodedata

from .cognitive_feedback import is_free_key, render_rules
from .context_budget import fingerprint, size
from .memory_associations import keywords

_CONDITION = re.compile(r"\b(?:si|quand|lorsque|lorsqu|pendant|sauf|dans le cas|à chaque fois)\b", re.I)


def _canonical(value):
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def select_rules(rules, subject, limit, *, plan=None, replacement=False, live=False):
    """Deduplicate the view only. Keep the latest version of a given slot.

    Conditionality is just a tie breaker when the budget is exhausted. No
    words or classifications here can execute, change or authorize an action.
    """
    cost = (lambda text: len(text.encode())) if live else size
    fixed, ranked, seen, slots = [], [], set(), set()
    topics = set(keywords(subject))
    reasons = {}
    for revision, key, scope, value in sorted(rules, reverse=True):
        row = revision, key, scope, value
        slot = (key, scope)
        if slot in slots:
            reasons[row] = "révision remplacée"
            continue
        slots.add(slot)
        if not is_free_key(key):
            fixed.append(row)
            reasons[row] = "contrôle permanent"
            continue
        normalized = (_canonical(value), scope)
        if normalized in seen:
            reasons[row] = "préférence équivalente"
            continue
        seen.add(normalized)
        relevance = len(topics & set(keywords(key[6:].replace("_", " ") + " " + value)))
        conditional = bool(_CONDITION.search(value))
        reasons[row] = ("préférence liée au sujet" if relevance else
                        "préférence conditionnelle" if conditional else "préférence générale")
        ranked.append((min(relevance, 5), not conditional, revision, row))

    chosen = sorted(fixed, key=lambda x: (x[1], x[2]))
    if ranked:
        # Keep the latest explicit correction even without a subject (Live).
        newest = ranked[0]
        ranked.sort(key=lambda t: (t == newest, t[:3]), reverse=True)
    room = limit - cost(render_rules(chosen, replacement=replacement))
    for _, _, _, row in ranked:
        if room < 12:
            reasons[row] = "accessible sur demande"
            continue
        # Avoid quadratic work on a registry with many thousands of rules.
        if cost(row[3]) > room + 4:
            reasons[row] = "accessible sur demande"
            continue
        remaining = limit - cost(render_rules([*chosen, row], replacement=replacement))
        if remaining >= 0:
            chosen.append(row)
            room = remaining
        else:
            reasons[row] = "accessible sur demande"

    text = render_rules(chosen, replacement=replacement)
    if plan is not None:
        selected = set(chosen)
        plan.track("supervised", render_rules(rules, replacement=replacement), text,
                   quantity=len(chosen))
        plan.parts["supervised"]["discarded"] += len(rules) - len(chosen)
        for row in sorted(rules, reverse=True)[:30]:
            plan.details.append({"group": "supervised", "reason": reasons[row], "rule": fingerprint(row[0]),
                                 "label": "Règle " + fingerprint(row[0]), "selected": row in selected})
    return text, tuple(chosen)


def tool_menu(note, subject, plan, *, full="", live=False):
    if not hasattr(note, "catalog"):
        plan.track("tools", note + full, reason="contrat des capacités")
        return note + full
    compact = note.catalog()
    words = set(keywords(subject))
    scored = []
    for key, text in note.guides.items():
        overlap = words & set(keywords(key + " " + text))
        if overlap:
            scored.append((len(overlap) / max(1, len(set(keywords(text)))) ** .5, key))
    selected = set()
    for _, key in sorted(scored, reverse=True)[:2]:
        if live:
            # Spoken turns already delegate lookups to the classic backend.
            break
        detail = "\n" + note.guides[key]
        if size(compact + detail) <= 2 * plan.targets["tools"]:
            compact += detail
            selected.add(key)
    plan.track("tools", str(note) + full, compact, reason="catalogue permanent")
    for key in note.guides:
        plan.details.append({"group": "tools", "reason": "guide chargé" if key in selected
                             else "guide disponible sur demande", "label": key,
                             "selected": key in selected})
    return compact
