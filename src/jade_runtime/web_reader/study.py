"""Resumable reading. Advance only after a complete response about each segment."""
import asyncio
import hashlib
import re
import time

from ..context_budget import CURRENT, size
from ..disclosure import redact_text
from .transport import ReadError


def _segment(text, start):
    end = min(start + 18000, len(text))
    while size(text[start:end]) > 5800:
        end = start + (end-start)*3//4
    if end < len(text):
        brk = text.rfind("\n", start + (end-start)//2, end)
        if brk >= 0:
            end = brk+1
    return end


def _checkpoint(store, entry, task, update=None):
    with store.connect() as db:
        if update is not None:
            start, end, summary = update
            db.execute("DELETE FROM notes WHERE ref=? AND task=? AND until_pos<=?",
                       (entry.ref, task, start))
            db.execute("""INSERT OR REPLACE INTO notes(ref,task,pos,until_pos,text)
                          VALUES(?,?,?,?,?)""", (entry.ref, task, start, end, summary))
        row = db.execute("""SELECT until_pos,text FROM notes WHERE ref=? AND task=?
                            ORDER BY until_pos DESC LIMIT 1""", (entry.ref, task)).fetchone()
        return row or (0, "")


async def study(store, entry, question, review):
    """No unbounded jobs. Checkpoint against the immutable edition, not the current URL."""
    if not callable(review):
        raise ReadError("Analyse IA disponible dans la conversation Jade. Utilise read pour le texte.")
    question = " ".join(question.split())
    if not question:
        raise ReadError("Précise l’objectif de lecture intégrale.")
    task = hashlib.sha256(question.casefold().encode()).hexdigest()
    position, summary = await asyncio.to_thread(_checkpoint, store, entry, task)
    text = entry.doc.text
    plan = CURRENT.get()
    live = plan is not None and plan.mode == "delegated"
    deadline = min(time.perf_counter()+23, plan.started+29 if live else float("inf"))
    interrupted = ""
    for _ in range(3):
        if position >= len(text):
            break
        remaining = deadline-time.perf_counter()
        if remaining < 2:
            interrupted = "Temps de parole réservé. Reprendre au prochain échange."
            break
        end = await asyncio.to_thread(_segment, text, position)
        try:
            async with asyncio.timeout(remaining):
                note = await review(question, summary, text[position:end], position, end)
            if not isinstance(note, str) or not note.strip() or len(note) > 4000:
                raise ValueError("invalid study note")
        except Exception:
            interrupted = "Analyse interrompue. La dernière portion non confirmée reste à relire."
            break
        position, summary = await asyncio.to_thread(
            _checkpoint, store, entry, task, (position, end, redact_text(note)))
    return {**entry.info(), "objectif": question, "synthèse_cumulative": summary,
            "analysé_jusqu’à": position, "reste": len(text)-position,
            "intégralité_du_texte_analysée": bool(text and position == len(text)),
            "suite": interrupted or ("Reprendre avec la même référence et le même objectif."
                                     if position < len(text) else "")}


def compare(entries, query):
    """Provide directly attributable evidence. No numerical confidence invented."""
    if len({e.doc.url for e in entries}) < 2:
        raise ReadError("Il faut au moins deux sources distinctes.")
    words = set(re.findall(r"\w{3,}", query.casefold()))
    sources = []
    for entry in entries:
        text = entry.doc.text
        candidates = []
        for start in range(0, len(text), 600):
            block = text[start:start+780]
            tokens = set(re.findall(r"\w{3,}", block.casefold()))
            score = len(words & tokens)
            if query and query.casefold() in block.casefold():
                score += len(words) + 1
            if score or not query:
                candidates.append((score, start, block))
        best = sorted(candidates, key=lambda x: (-x[0], x[1]))[:2]
        sources.append({**entry.info(), "extraits": [
            {"offset": start, "texte": block} for _, start, block in best]})
    return {"sources": sources, "consigne": "Comparer les faits, dates, désaccords et limites des extraits."}
