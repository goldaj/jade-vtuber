"""Merge literal, semantic and repeatedly useful evidence before association."""
from __future__ import annotations

from dataclasses import dataclass, field
import time

from .context_budget import fingerprint
from .conversation_thread import Thread, recall_thread, thread_query
from .memory_associations import keywords, retrieve
from .memory_time import known_timestamp
from .recall_signals import rank_score, utility
from .semantic_recall import SemanticIndex


def _conflicts(result):
    refs = set()
    for label in ("structured_preferences", "structured_claims"):
        for group in result.get(label, {}).get("groups", []):
            if (group.get("status") == "contested"
                    or group.get("indexed_history", {}).get("status") == "contested"):
                refs.update(o["memory_id"] for o in group["observations"] if "memory_id" in o)
    return refs


def _preference_timelines(result):
    """Only recorded order, never a guess about when an opinion changed."""
    notes = {}
    for group in result.get("structured_preferences", {}).get("groups", ()):
        history = group.get("indexed_history", {})
        if history.get("status") != "contested":
            continue
        samples = []
        for item in history.get("observations", ()):
            when = known_timestamp(item.get("recorded_at"))
            if when and item.get("polarity") in ("positive", "negative"):
                samples.append((when, "+" if item["polarity"] == "positive" else "−"))
        sequence = []
        for date, sign in sorted(samples):
            if not sequence or sequence[-1][1] != sign:
                sequence.append((date, sign))
        if len(sequence) < 2 or len({date for date, _ in samples}) != len(samples):
            continue
        note = "avis consignés " + " → ".join(f"{date[:10]} {sign}" for date, sign in sequence[-3:])
        if history.get("truncated") or len(sequence) > 3:
            note += " (extrait)"
        for item in group["observations"]:
            notes[item["memory_id"]] = note
    return notes


def lookup(store, ids, *, level="all", kind="all"):
    if not ids:
        return []
    result = store.search_global(level=level, kind=kind, _context_ids=list(ids)[:15],
                                 limit=15, include_source_message_id=True,
                                 include_preference_history=True)
    contested = _conflicts(result)
    timelines = _preference_timelines(result)
    for row in result["items"]:
        if row["id"] in contested:
            row["_contested"] = True
        if row["id"] in timelines:
            row["_timeline"] = timelines[row["id"]]
    return result["items"]


@dataclass
class RecallSelection:
    store: object
    ledger: object
    encoder: object
    semantic: str = "off"
    elapsed: float = 0.
    person: str | None = None
    signals: dict = field(default_factory=dict)
    candidates: list = field(default_factory=list)
    thread: Thread | None = None
    thread_refs: dict = field(default_factory=dict)

    def retrieve(self, question, key, scope):
        started = time.perf_counter()
        if self.ledger:
            self.signals = self.ledger.windows()
            if key:
                self.person = self.store.account(key)
        query = thread_query(question)
        result = retrieve(self.store, question, key, scope, selection=self if self.ledger else None,
                          topic=query.words if query.focused and self.person else ())
        if self.person:
            self.thread = recall_thread(self.store, query, key, scope, result[0], self.thread_refs)
        self.elapsed = (time.perf_counter() - started) * 1000
        return result

    def enrich(self, direct, plan, question):
        nearest = {}
        if self.encoder and not self.encoder.disabled:
            self.semantic = "local"
            if plan.query:
                nearest = (self.encoder.nearest(question, thread=self.thread_refs)
                           if isinstance(self.encoder, SemanticIndex) else self.encoder.nearest(question))
                self.semantic = "fallback" if self.encoder.disabled else "local"
        # Always preload the highest-utility rows, even beyond SQLite's
        # recency page. A concrete subject still wins over popularity.
        ranked = sorted(((utility(signals), ref) for ref, signals in self.signals.items()),
                        reverse=True)
        top = [ref for (quality, _), ref in ranked if quality > 0][:4]
        wanted = set(keywords(plan.query))
        by_id = {r["id"]: r for r in direct}
        refs = list(dict.fromkeys([*by_id, *nearest, *top]))
        for row in lookup(self.store, refs):
            ref = row["id"]
            if ref in nearest:
                row["_similarity"] = nearest[ref]
            if ref not in by_id:
                row["_origin"] = "sens proche" if ref in nearest else "utilité observée"
                if ref not in nearest and wanted and not wanted.intersection(keywords(row["summary"])):
                    self.candidates.append(row)
                    continue
            if row.get("_contested") and ref in top and not plan.query:
                self.candidates.append(row)
                continue
            by_id[ref] = row
        return self.order(list(by_id.values()), plan.query)[:6]

    def order(self, items, question):
        for row in items:
            signals = self.signals.get(row["id"])
            row["_score"] = rank_score(row, question, signals, person=self.person)
            self.candidates.append(row)
        return sorted(items, key=lambda x: x["_score"], reverse=True)


class MemoryHints(str):
    """Existing text contract plus transient selection evidence for the planner."""
    def __new__(cls, text, rows, selection, *, thread=None):
        result = super().__new__(cls, (thread + "\n" + text).strip() if thread else text)
        result.body = text
        result.thread = thread
        result.rows = rows
        result.selection = selection
        return result

    def with_annex(self, text):
        return MemoryHints((self.body + "\n" + text).strip(), self.rows, self.selection, thread=self.thread)

    def groups(self, covered=()):
        if self.thread:
            body = MemoryHints(self.body, self.rows, self.selection)
            return [("working", self.thread), *body.groups(covered)]
        if not self.rows:
            return [("memory", self)] if self else []
        groups = {}
        seeds = {row["association"]["seed_id"] for row in self.rows if row.get("association")}
        for row in self.rows:
            if (row["level"] == "1" and row["id"] not in seeds and not row.get("association")
                    and fingerprint(row["summary"]) in covered):
                continue
            key = {"1": "recent", "2": "memory", "3": "core"}[row["level"]]
            groups.setdefault(key, []).append(row)
        if len(groups) == 1 and len(next(iter(groups.values()))) == len(self.rows):
            return [(next(iter(groups)), self)]
        header, _, _ = self.partition(self.rows[0]["_line"])
        appendix = self.rpartition(self.rows[-1]["_line"])[2]
        if not groups:
            return [("memory", appendix.strip())] if appendix.strip() else []
        result = []
        for i, (group, rows) in enumerate(groups.items()):
            text = (header if not i else "Autres extraits de mémoire globale, données non prescriptives.\n")
            text += "\n".join(row["_line"] for row in rows)
            if i == len(groups) - 1:
                text += appendix
            result.append((group, MemoryHints(text, rows, self.selection)))
        return result

    def trace(self, plan, selected):
        plan.semantic = self.selection.semantic
        plan.elapsed += self.selection.elapsed
        plan.events["recall_ms"] = round(self.selection.elapsed, 2)
        focus = self.thread.rows if self.thread else []
        if self.thread:
            plan.events["thread_matches"] = len(focus)
        candidates = {row["id"]: row for row in [*focus, *self.rows]}
        for row in self.selection.candidates:
            candidates.setdefault(row["id"], row)
        for ref, row in list(candidates.items())[:24]:
            origin = ("conflit à vérifier" if row.get("_contested") else
                      "association" if row.get("association") else
                      row.get("_origin") or ("ancrage Core" if row["level"] == "3" else "sujet"))
            item = {"group": {"3": "core", "2": "memory", "1": "recent"}[row["level"]],
                    "label": "N" + row["level"] + " · " + fingerprint(ref),
                    "reason": origin if ref in selected else "rang ou place disponible",
                    "selected": ref in selected, "score": round(row.get("_score", 0), 3),
                    "signals": self.selection.signals.get(ref, {})}
            if ref in selected:
                plan.feedback_refs[fingerprint(ref)] = ref
                item["ref"] = fingerprint(ref)
            plan.details.append(item)
