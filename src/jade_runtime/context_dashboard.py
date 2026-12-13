"""Read the latest decisions of the local context selector from the private app."""
from __future__ import annotations

import asyncio
from copy import deepcopy
import re

from .disclosure import redact_text
from .context_budget import fingerprint
from .cognitive_feedback import rule_description
from .recall_selection import lookup


def _hydrate(ledger, refs, turn, request):
    key = turn["key"]
    ids = list(refs.values())
    # A forgotten or expired record must disappear even from an older turn.
    rows = {r["id"]: r for i in range(0, len(ids), 15)
            for r in lookup(ledger.store, ids[i:i + 15])}
    if "feedback" in request:
        ref = refs.get(request["ref"])
        if ref not in rows or not ledger.feedback(ref, key, request["feedback"]):
            raise LookupError("observation unavailable")
    feedback = ledger.feedback_for(key)
    for choice in turn["choices"]:
        ref = refs.get(choice.get("ref"))
        if ref in rows:
            text = redact_text(rows[ref]["summary"])
            choice["excerpt"] = text if len(text) <= 165 else text[:162] + "…"
            if ref in feedback:
                choice["feedback"] = feedback[ref]


async def dashboard(runtime, request):
    if (not isinstance(request, dict) or set(request) not in (set(), {"key"}, {"key", "ref", "feedback"})
            or any(not isinstance(request[name], str) or not re.fullmatch(pattern, request[name])
                   for name, pattern in (("key", r"[a-f0-9]{32}"), ("ref", r"[a-f0-9]{10}")) if name in request)
            or ("feedback" in request and (type(request["feedback"]) is not int
                                           or request["feedback"] not in (-1, 0, 1)))):
        raise ValueError("invalid context request")
    journal = getattr(getattr(runtime, "dialogue", None), "context_journal", None)
    if journal is None:
        raise LookupError("context unavailable")
    view = deepcopy(journal.view(key=request.get("key", "")))
    turn = view["turn"]
    if turn is None and "key" in request:
        raise LookupError("unknown turn")
    ledger = getattr(getattr(runtime, "memory_service", None), "ledger", None)
    refs = journal.references(turn["key"]) if turn else {}
    if "feedback" in request and not (ledger and refs):
        raise LookupError("observation unavailable")
    if ledger and refs:
        await asyncio.to_thread(_hydrate, ledger, refs, turn, request)
    if turn and any("rule" in item for item in turn["choices"]):
        identity = await runtime.dialogue.identity_snapshot()
        rules = {fingerprint(rule[0]): rule for rule in identity.rules}
        for item in turn["choices"]:
            rule = rules.get(item.get("rule"))
            if rule:
                _, key, scope, value = rule
                item["label"] = key.removeprefix("libre:").replace("_", " ").replace("-", " ")
                description = redact_text(rule_description(key, value))
                item["excerpt"] = f"{scope} · {description}"
    return view
