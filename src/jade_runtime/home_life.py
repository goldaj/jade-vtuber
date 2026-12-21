"""Jade's simulated free time. No scheduler, network access or model calls."""
from __future__ import annotations

import asyncio
import logging
import math
import sqlite3

LOG = logging.getLogger(__name__)
# A cycle includes a short pause. The counters belong to the objects, not a tab.
# room -> activity, stable object, seconds per step, steps per break, pause
SCENES = {"bedroom": ("reading", "night-garden", 90, 8, 120),
          "living": ("drawing", "leaf-sketchbook", 240, 3, 150),
          "kitchen": ("tea", "green-teapot", 180, 1, 420)}
# Coordinates in the original portrait plates, before responsive crop or avatar framing.
LANDMARKS = {
    "bedroom": {"window": (.825, .33), "lamp": (.18, .35), "picture": (.38, .31),
                "bed": (.07, .59), "rug": (.54, .77)},
    "living": {"window": (.087, .32), "lamp": (.50, .14), "picture": (.375, .30),
               "moon": (.094, .446), "chess": (.611, .609), "cup": (.88, .509),
               "plush": (.735, .223), "book": (.417, .49)},
    "kitchen": {"window": (.087, .325), "lamp": (.531, .15), "cup": (.096, .52),
                "hydrangea": (.154, .406), "sink": (.35, .45), "stove": (.747, .445),
                "fridge": (.948, .46)},
    "dressing": {"lamp": (.166, .373), "embroidery": (.363, .378),
                 "bench": (.182, .594), "sewing_basket": (.061, .652),
                 "wardrobe": (.796, .393), "curtain": (.939, .433), "rug": (.51, .84)},
}
QUIET_SECONDS = 75
PLACES = {"bedroom": "chambre", "living": "salon", "kitchen": "cuisine"}


def _occupation(room, seconds):
    kind, item, step, count, pause = SCENES[room]
    round_, elapsed = divmod(int(seconds), step * count + pause)
    resting = elapsed >= step * count
    part = round_ * count + min(count - 1, elapsed // step)
    if kind == "reading":
        volume, page = divmod(part, 160)
        detail = f"Lecture · tome {volume + 1}, p. {page + 1}"
        label = f"Page {page + 1}"
    elif kind == "drawing":
        label = detail = f"Croquis nº {part + 1}"
    else:
        label = detail = "Thé vert"
    return {"kind": "rest" if resting else kind, "object": item,
            "step": part + 1, "detail": detail, "label": "Petite pause" if resting else label,
            "remaining_s": step * count + pause - elapsed if resting else step - elapsed % step}


class HomeLife:
    """Advance the last confirmed room lazily, including time away from the PC."""

    def __init__(self, store, clock, room):
        self.store, self.clock = store, clock
        self.room = room
        self.elapsed = dict.fromkeys(SCENES, 0.0)
        self.resume_at = clock() + QUIET_SECONDS
        self.interrupted = None
        self._task = None
        self._dirty = False
        self._saved_at = None
        if store is not None:
            with store.transaction() as db:
                db.execute("""CREATE TABLE IF NOT EXISTS jade_occupations (
                    slot INTEGER PRIMARY KEY CHECK(slot=1), room TEXT NOT NULL,
                    bedroom REAL NOT NULL, living REAL NOT NULL, kitchen REAL NOT NULL,
                    resume_at REAL NOT NULL, changed REAL NOT NULL)""")
                row = db.execute("SELECT room, bedroom, living, kitchen, resume_at, changed "
                                 "FROM jade_occupations WHERE slot=1").fetchone()
            if row:
                previous, *times, resume, saved = row
                if (previous in LANDMARKS and all(type(t) in (float, int) and math.isfinite(t)
                                             and 0 <= t < 10**11 for t in (*times, resume, saved))):
                    self.elapsed.update(zip(SCENES, times))
                    if previous == room and resume <= clock() + QUIET_SECONDS:
                        self.resume_at = resume
                    self._saved_at = saved

    def _passed(self, now):
        return max(0, now - self.resume_at)

    def state(self):
        if self.room is None:
            return None
        now = self.clock()
        info = {"room": self.room, "simulated": True, "objects": list(LANDMARKS[self.room])}
        # A room may have landmarks without an occupation or a persistent counter.
        if self.room not in SCENES:
            return {**info, "status": "idle"}
        if now < self.resume_at:
            return {**info, "status": "paused", "recent": self.interrupted,
                    "resume_in_s": math.ceil(self.resume_at - now)}
        return {**info, "status": "active", "activity": _occupation(
            self.room, self.elapsed[self.room] + self._passed(now))}

    def note(self):
        view = self.state()
        if not view:
            return ""
        if view["status"] == "idle":
            return "Maison simulée · dressing sous les combles, sans fenêtre, éclairé par une applique."
        if view["status"] == "active":
            what, when = self._description(view["activity"]), "en cours"
        elif view["recent"] and 0 <= self.clock() - view["recent"]["at"] <= 900:
            what, when = view["recent"]["label"], "interrompue par la conversation"
        else:
            return ""
        return (f"Maison simulée · {PLACES[self.room]} · {what} ({when}). "
                "Vérifie body_state.home pour l’état actuel. N’invente ni livre lu ni image produite.")

    @staticmethod
    def _description(activity):
        return activity["label"] if activity["kind"] == "rest" else activity["detail"]

    async def arrived(self, room):
        if room == self.room and (self.store is None or self._saved_at is not None):
            return
        now = self.clock()
        if self.room in SCENES:
            self.elapsed[self.room] += self._passed(now)
        self.room = room
        self.interrupted = None
        self.resume_at = now + QUIET_SECONDS
        if self.store is not None:
            self._checkpoint()
            await self.flush()

    def interact(self):
        if self.room not in SCENES:
            return
        now = self.clock()
        occupied = now >= self.resume_at
        if occupied:
            self.elapsed[self.room] += self._passed(now)
            last = _occupation(self.room, self.elapsed[self.room])
            self.interrupted = {"at": int(now), "kind": last["kind"], "label": self._description(last)}
        self.resume_at = now + QUIET_SECONDS
        # Coalesce transcript deltas. A slow disk never blocks Live or audio.
        if self.store is not None and (occupied or self._saved_at is None or now - self._saved_at >= 30):
            self._checkpoint()

    def _checkpoint(self):
        self._dirty = True
        self._saved_at = self.clock()
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._flush_pending(), name="jade-occupation")

    def _save(self, values):
        with self.store.transaction() as db:
            db.execute("INSERT OR REPLACE INTO jade_occupations VALUES (1, ?, ?, ?, ?, ?, ?)", values)

    async def _flush_pending(self):
        while self._dirty:
            self._dirty = False
            values = (self.room, *self.elapsed.values(), self.resume_at, self._saved_at)
            try:
                await asyncio.to_thread(self._save, values)
            except (OSError, sqlite3.Error):
                self._saved_at = None
                LOG.warning("Progression des occupations conservée en mémoire")

    async def flush(self, *, final=False):
        if final and self.store is not None and self.room is not None:
            self._checkpoint()
        if self._task is not None:
            await asyncio.shield(self._task)
