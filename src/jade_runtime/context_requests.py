"""Final wire check, including stateless Responses continuations and tool output."""
from __future__ import annotations

import json
import time

from .context_budget import (CURRENT, MIN_OUTPUT_RESERVE, ContextJournal, ContextOverflow, count,
                             field, fingerprint, fits, size, wire)
from .wardrobe_views import VisualState

PAGE = "jade_read_result"
PAGE_TOOL = {
    "type": "function", "name": PAGE, "strict": True,
    "description": ("Lire la suite d’un résultat partiel du tour sans relancer l’action. "
                    "Réutilise ref et offset. Filtre facultatif sur le nom du champ ou sa valeur."),
    "parameters": {
        "type": "object", "additionalProperties": False,
        "properties": {"ref": {"type": "string"}, "offset": {"type": "integer"},
                       "filter": {"type": "string"}},
        "required": ["ref", "offset", "filter"],
    },
}


_FRONT = ("status", "service_up", "as_of", "observed_at", "age_seconds", "age",
          "account", "currency", "total_net_pnl", "summary", "next_cursor", "count", "has_more")


def _rows(data, path=()):
    """Pages retain structured paths. Never slice JSON, numbers or tool calls."""
    if isinstance(data, dict) and data:
        # A report can be wrapped in another object. Prioritise totals, units
        # and timestamps at every level, even when a long table comes first.
        for key in (*[k for k in _FRONT if k in data], *[k for k in data if k not in _FRONT]):
            yield from _rows(data[key], (*path, key))
    elif isinstance(data, list) and data:
        for index, value in enumerate(data):
            if len(wire(value).encode()) < 700:
                yield [(*path, index), value]
            else:
                yield from _rows(value, (*path, index))
    elif isinstance(data, str) and len(wire(data).encode()) > 600:
        offset = 0
        while offset < len(data):
            part = data[offset:offset + 400]
            while len(wire(part).encode()) > 600:
                part = part[:len(part) // 2]
            yield [path, part, {"début": offset, "longueur": len(data)}]
            offset += len(part)
    else:
        yield [path, data]


def _page(ref, rows, offset, needle="", *, budget=900):
    if needle:
        needle = needle.casefold()
        rows = [r for r in rows if needle in wire(r).casefold()]
    page = {"ref": ref, "partiel": True, "lecture": PAGE, "total": len(rows),
            "offset": offset, "champs": [], "next_offset": None}
    left = budget - size(wire(page)) - 12
    for row in rows[offset:]:
        cost = size(wire(row)) + 2
        if cost > left:
            break
        page["champs"].append(row)
        left -= cost
    after = offset + len(page["champs"])
    if after < len(rows) and after == offset and budget >= 900:
        return {"status": "champ trop volumineux, préciser le filtre", "ref": ref,
                "offset": offset, "partiel": True, "next_offset": None}
    if after < len(rows):
        page["next_offset"] = after
    return page


def read_result(arguments, plan=None):
    plan = plan or CURRENT.get()
    try:
        args = json.loads(arguments)
        ref, offset, needle = args["ref"], args["offset"], args["filter"]
        if (plan is not None and type(offset) is int and offset >= 0
                and isinstance(needle, str) and len(needle) <= 120 and ref in plan.pages):
            return _page(ref, plan.pages[ref], offset, needle)
    except (ValueError, KeyError, TypeError):
        pass
    return {"status": "résultat indisponible pour ce tour"}


def _reduce_output(plan, item, budget):
    raw = item["output"]
    ref = fingerprint(item["call_id"])
    if ref not in plan.pages:
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            data = raw
        if isinstance(data, dict) and data.get("lecture") == PAGE and data.get("ref") in plan.pages:
            # Previously fetched pages may shrink, never recursively nest them.
            return {**item, "output": wire({k: data[k] for k in ("ref", "lecture", "offset", "partiel")})}
        plan.pages[ref] = list(_rows(data))
    page = _page(ref, plan.pages[ref], 0, budget=budget)
    return {**item, "output": wire(page)}


def _drop_groups(messages, plan):
    """Only original optional messages. Provider reasoning, calls and results stay paired."""
    last_user = max((i for i, x in enumerate(messages) if field(x, "role") == "user"), default=-1)
    groups, unit = {}, 0
    for i, entry in enumerate(messages[:last_user] if last_user >= 0 else ()):
        role = field(entry, "role")
        if role not in ("user", "assistant"):
            continue
        if i < len(plan.roles):
            category, priority, unit = plan.roles[i]
        else:
            if role == "user" or not i or field(messages[i-1], "role") != "user":
                unit = i
            category, priority = "recent", min(99, unit)
        if priority >= 100:
            continue
        groups.setdefault((priority, unit, category), []).append(i)
    return sorted(groups.items(), key=lambda p: p[0][0])


def _earlier_reads(messages, results):
    """Whole read-only groups only. Retain the newest result and all possible writes."""
    start = max((i+1 for i, x in enumerate(messages) if field(x, "role") == "user"), default=0)
    for end in results[:-1]:
        response = messages[start:end]
        calls = [x for x in response if field(x, "type") == "function_call"]
        name = str(field(calls[0], "name")) if len(calls) == 1 else ""
        if ((name in (PAGE, "jade_search_memory")
             or (name.startswith("jade_web_") and name != "jade_web_watch"))
                and field(calls[0], "call_id") == messages[end]["call_id"]
                and all(field(x, "type") in ("message", "reasoning", "function_call") for x in response)):
            yield name, range(start, end + 1)
        start = end + 1


def _check(plan, params):
    original = params["input"]
    messages = list(original)
    tools = params.get("tools")
    if tools is not None:
        plan.tools = [t["name"] for t in tools]
        if not plan.requests:
            plan.track("tools", wire(tools), reason="schémas disponibles", quantity=len(tools))
    results = [i for i, x in enumerate(original)
               if isinstance(x, dict) and x.get("type") == "function_call_output"
               and isinstance(x.get("output"), str)]
    allowed = plan.available
    params["max_output_tokens"] = plan.output
    removed = set()

    def render():
        params["input"] = [x for i, x in enumerate(messages) if i not in removed]
        if tools is not None and plan.pages and PAGE_TOOL not in tools:
            params["tools"] = [*tools, PAGE_TOOL]
        return wire(params)

    # One huge table must not consume the whole extended budget. Keep it
    # pageable. Ordinary Web pages and search results stay intact by default.
    for i in results:
        if len(original[i]["output"].encode()) > 32_768:
            messages[i] = _reduce_output(plan, original[i], 1100 if i == results[-1] else 380)
    raw = render()
    if (results or tools) and not fits(raw, allowed):
        plan.expand_for_tools()
        allowed = plan.available
    if results and not fits(raw, allowed):
        # Older excerpts can be reopened. Do not lose the newest source
        # just because it happens to be the largest result.
        for i in results[:-1]:
            if messages[i] is not original[i] or len(original[i]["output"].encode()) < 800:
                continue
            compact = _reduce_output(plan, original[i], 380)
            if len(compact["output"]) < len(original[i]["output"]):
                messages[i] = compact
                raw = render()
                if fits(raw, allowed):
                    break
    if not fits(raw, allowed):
        for (_, _, group), indices in _drop_groups(original, plan):
            removed.update(indices)
            raw = render()
            if fits(raw, allowed):
                break
    # A long browsing chain can swamp the turn even after paging every output.
    # Preserve complete call/reasoning/result groups and never evict a write.
    # The full source remains in the reader, accessible via revisit and read.
    ceiling = max(allowed, plan.limit - plan.margin - MIN_OUTPUT_RESERVE)
    if len(results) > 1 and not fits(raw, ceiling):
        for name, group in _earlier_reads(original, results):
            removed.update(group)
            plan.events["prior_web_reads_omitted" if name.startswith("jade_web_")
                        else "prior_lookups_omitted"] += 1
            raw = render()
            if fits(raw, ceiling):
                break
    if results and not fits(raw, ceiling):
        i = results[-1]
        if messages[i] is original[i] and len(original[i]["output"].encode()) >= 800:
            compact = _reduce_output(plan, original[i], 1100)
            if len(compact["output"]) < len(original[i]["output"]):
                messages[i] = compact
                raw = render()
    if not fits(raw, allowed) and plan.fit_required(raw):
        params["max_output_tokens"] = plan.output
        allowed = plan.available
        raw = render()
    if not fits(raw, allowed):
        plan.events["rejected_bytes"] = len(raw.encode())
        plan.events["rejected_budget_units"] = size(raw)
        plan.status = "limite locale"
        raise ContextOverflow("Le contenu indispensable dépasse le budget du tour")
    plan.omitted.clear()
    plan.events["excluded_messages"] = len(removed)
    if removed:
        for i in removed:
            if i < len(plan.roles):
                group = plan.roles[i][0]
                text = field(original[i], "content")
                if isinstance(text, str):
                    plan.omitted[group] = plan.omitted.get(group, 0) + count(text)
            if not plan.requests:
                # Never credit a memory excluded before the first call.
                memory = plan.memory_refs.pop(i, None)
                for row in getattr(memory, "rows", ()):
                    ref = fingerprint(row["id"])
                    plan.feedback_refs.pop(ref, None)
                    for decision in plan.details:
                        if decision.get("ref") == ref:
                            decision.update(selected=False, reason="contrôle final du budget")
    if results:
        plan.parts["results"].clear()
        for i in results:
            kept = "" if i in removed else messages[i]["output"]
            plan.track("results", original[i]["output"], kept,
                       reason="consultation antérieure écartée" if i in removed else
                       "pages disponibles" if messages[i] is not original[i] else "résultat complet")
    # Reserve units for small low-detail views, never tokenize JPEG/base64.
    # Keep the latest comparison intact. An older view, or one whose matching
    # text was paged, must not push out dialogue, actions or the answer.
    image_units = 0
    for i in reversed(range(len(params["input"]))):
        item = params["input"][i]
        if not isinstance(item, VisualState):
            continue
        units = 512 * len(item.images)
        if not fits(raw, plan.available - image_units - units):
            plan.expand_for_tools()
        kept = fits(raw, plan.available - image_units - units)
        if kept:
            image_units += units
        else:
            params["input"][i] = dict(item)
        plan.track("results", units, units if kept else 0, reason="vues du dressing", quantity=len(item.images))
    plan.request(raw, image_units=image_units)
    return params


def guard_request(params, plan=None):
    # Stateless callers (including small focused backend tasks) retain the
    # same final size check. Dialogue owns the multi-round context.
    plan = plan or CURRENT.get() or ContextJournal().begin(
        "backend", model=params["model"], output_tokens=params["max_output_tokens"])
    started = time.perf_counter()
    try:
        return _check(plan, params)
    finally:
        plan.elapsed += (time.perf_counter() - started) * 1000


def observe_usage(usage):
    if (plan := CURRENT.get()) is not None:
        plan.usage(usage)
