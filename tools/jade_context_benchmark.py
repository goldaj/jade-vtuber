"""Offline acceptance on fictional French memories. Run as python -m tools.jade_context_benchmark."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
import statistics
import tempfile
import time

from src.jade_runtime.context_budget import load_counter, count
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.memory_service import MemoryService
from src.jade_runtime.memory_store import MemoryStore
from src.jade_runtime.messages import Incoming
from src.jade_runtime.semantic_recall import SemanticIndex

# Separate from the corpus used to set the confidence threshold.
SAMPLES = (
    ("Mon frère a réparé sa bicyclette.", "Mon frangin a remis son vélo en état."),
    ("Il a perdu ses clés dans le jardin.", "Ses clefs ont disparu dehors, parmi les fleurs."),
    ("Ma grand-mère cuisine un gâteau au chocolat.", "Mamie prépare un dessert au cacao."),
    ("Le chien dort près du feu.", "Le toutou fait la sieste devant la cheminée."),
    ("J’habite au dernier étage de l’immeuble.", "Mon logement est tout en haut du bâtiment."),
    ("La route est bloquée par la neige.", "La circulation est impossible à cause des chutes de flocons."),
    ("Je cherche un emploi.", "Je voudrais trouver du travail."),
    ("Le film débute à vingt heures.", "La séance de cinéma commence à huit heures du soir."),
    ("Le capitaine a quitté le navire.", "Le commandant est descendu du bateau."),
    ("Je dois aller chez le dentiste.", "J’ai rendez-vous pour soigner mes dents."),
    ("Camille joue du violon.", "Quel instrument pratique Camille ?"),
    ("Le glacier de Chamonix recule.", "Parle-moi du glacier de Chamonix."),
)
NEGATIVE = ("Comment marche une imprimante ?", "Jade, connais-tu le tennis ?", "Du nouveau sur Mars ?",
            "Comment rempoter mes cactus ?", "Quel est le cours de la couronne norvégienne ?")
OWNER = ("microphone", "goldaj")


def distribution(samples):
    return {"median_ms": round(statistics.median(samples), 2),
            "p95_ms": round(sorted(samples)[(len(samples) * 95 + 99) // 100 - 1], 2)}


class Offline:
    async def complete(self, messages):
        self.size = count(json.dumps(messages, ensure_ascii=False))
        return "[INTENT:neutral] D’accord."


async def benchmark(path):
    if not load_counter():
        raise SystemExit("Compteur local manquant")
    store = MemoryStore(path)
    store.enable(OWNER)
    for statement, _ in SAMPLES:
        store.put(OWNER, kind="ordinary", scope="person", summary=statement)
    encoder = SemanticIndex.open(store.recall_ledger)
    if not encoder:
        raise SystemExit("Installer l’extra context puis les ressources locales")
    while encoder.update():
        pass
    backend = Offline()
    service = MemoryService(store, backend)
    results = {}
    questions = [*SAMPLES, *(("", q) for q in NEGATIVE)]
    for name in ("lexical", "hybride"):
        service.encoder = encoder if name == "hybride" else None
        correct = extras = unrelated = total_bytes = 0
        times = []
        for expected, text in questions:
            start = time.perf_counter()
            result = await service.context_for(Incoming("mobile", "Goldaj", text, force_reply=True))
            times.append(1000 * (time.perf_counter() - start))
            items = [r["summary"] for r in result.rows]
            if expected:
                correct += expected in items[:3]
                extras += len([s for s in items[:3] if s != expected])
            else:
                unrelated += bool(items)
            total_bytes += len(result.encode())
        results[name] = dict(top3=correct, extra=extras, false_on_negative=unrelated,
                             bytes=total_bytes, **distribution(times))
    history = [entry for n in range(80) for entry in
               ({"role": "user", "content": f"Question numéro {n}. Je valide cette proposition."},
                {"role": "assistant", "content": f"Point numéro {n} compris. Nous avons choisi le matin."})]
    for selective in (False, True):
        # Same input, fixed synthetic history, no provider calls.
        dialogue = Dialogue(backend, "Jade", selective_context=selective)
        times = []
        for n in range(25):
            message = Incoming("mobile", "Goldaj", SAMPLES[n % len(SAMPLES)][1], force_reply=True)
            hints = await service.context_for(message)
            dialogue.history.pop(message.history_key, None)
            await dialogue.respond(message, history_messages=history, memory_context=hints)
            times.append(dialogue.context_journal.view()["turn"]["timings_ms"])
        results["selection" if selective else "historique_24h"] = dict(
            input_estimate=backend.size, **distribution(times))
    await service.close()
    print(json.dumps(results, ensure_ascii=False, indent=2))
    if (results["hybride"]["top3"] <= results["lexical"]["top3"]
            or results["hybride"]["false_on_negative"] > results["lexical"]["false_on_negative"]
            or results["selection"]["input_estimate"] >= results["historique_24h"]["input_estimate"]):
        raise SystemExit("Comparaison non concluante")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        asyncio.run(benchmark(Path(root) / "corpus.sqlite3"))
