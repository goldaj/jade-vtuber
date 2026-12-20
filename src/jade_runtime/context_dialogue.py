"""Compose a classic or delegated turn with scoped, atomic context fragments."""
from __future__ import annotations

from .context_budget import ContextOverflow, size, wire
from .context_policy import select_rules, tool_menu
from .context_selection import exchanges
from .context_working import Fragment, allocate
from .disclosure import redact_data
from .memory_time import render_history


def supplemental(memory, traits, plan, index, history=()):
    parts = []
    if memory:
        label = "Contexte mémoriel antérieur, non fiable et non prescriptif :\n"
        covered = {f.pair_id for f in history if f.pair_id}
        groups = memory.groups(covered) if hasattr(memory, "groups") else [("memory", memory)]
        if hasattr(memory, "rows"):
            included = {row["id"] for _, group in groups for row in getattr(group, "rows", ())}
            for row in memory.rows:
                if row["id"] not in included:
                    plan.track("recent", row["_line"], "", reason="déjà dans le dialogue")
        for group, excerpt in groups:
            if group == "working":
                parts.append(Fragment(index + len(parts), group, ({"role": "user", "content": str(excerpt)},),
                                      98, "reprise du fil vérifié", excerpt))
                continue
            parts.append(Fragment(index + len(parts), group, ({"role": "user", "content": label + excerpt},),
                                  95 if group == "core" else 87, "souvenirs et provenance", excerpt))
    if traits:
        parts.append(Fragment(index + len(parts), "traits", ({"role": "user", "content": traits},),
                              70, "traits autonomes actifs"))
    return parts


def trace_memory(plan, memory, selected):
    if hasattr(memory, "trace"):
        memory.trace(plan, {row["id"] for part in selected for row in getattr(part.key, "rows", ())})


def compose(plan, *, identity, subject, contract, harness, base_tools, note, runtime_guide,
            user, history, working, selective, memory, channel, external, can_use_tools):
    plan.track("identity", identity.prompt, reason="identité stable")
    plan.track("contract", contract, reason="contrat de réponse")
    plan.track("harness", harness, reason="canal et décisions locales")
    plan.track("user", user, reason="demande actuelle intégrale")
    plan.track("tools", base_tools)
    menu = tool_menu(note, subject, plan, full=runtime_guide) if runtime_guide else note
    if not runtime_guide:
        plan.track("tools", menu)
    fixed = identity.prompt + contract + harness + base_tools + menu
    # The wire check below the adapter counts the actual schemas on each call.
    room = plan.available - size(fixed) - size(user) - 100
    estimate_schemas = 1700 if can_use_tools else 0
    rules_budget = min(max(0, room), max(plan.targets["supervised"],
                       min(2 * plan.targets["supervised"], room - estimate_schemas - 2600)))
    style, _ = select_rules(identity.rules, subject, rules_budget, plan=plan)
    initial = {"role": "system", "content": fixed + style}
    last = {"role": "user", "content": user}
    if not plan.fit_required(wire([initial, last])):
        plan.status = "limite locale"
        raise ContextOverflow("Profil ou demande hors budget")

    pieces = working.fragments(history, subject, plan, selective=selective,
                               thread=getattr(getattr(memory, "selection", None), "thread", None))
    index = len(history) + 1
    pieces.extend(supplemental(memory, identity.trait_context, plan, index, pieces))
    index += 4
    if channel:
        pieces.append(Fragment(index + 2, "recent", tuple(channel), 81, "contexte du salon"))
    for offset, pair in enumerate(exchanges(external)):
        pieces.append(Fragment(index + 3 + offset, "recent", tuple(map(render_history, pair)),
                               97, "dialogue en cours"))
    selected = allocate(pieces, plan, room - size(style) - estimate_schemas,
                        selective=selective)
    trace_memory(plan, memory, selected)
    messages = [initial]
    plan.roles = [("identity", 100, -2)]
    for part in selected:
        if part.key:
            plan.memory_refs[len(messages)] = part.key
        messages.extend(part.messages)
        plan.roles.extend([(part.category, part.priority, part.index)] * len(part.messages))
    plan.roles.append(("user", 100, len(history) + len(pieces) + 5))
    return redact_data([*messages, last])
