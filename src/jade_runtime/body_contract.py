"""Semantic incarnation boundary. The renderer owns timing and physical state.

A body command is not a GPU parameter, animation path or success assertion.
The r21 mobile and Jade AR renderers report the commands they can actually
play. New vocabulary does not advertise an unimplemented capability.
"""
from __future__ import annotations

import asyncio
from collections import OrderedDict
from dataclasses import dataclass
import re
import secrets
import time
from typing import Protocol

from .gestures import HEAD, PILOTS, SIDES
from .home_life import LANDMARKS, HomeLife
from .intent_engine import INTENTS
from .wardrobe import Wardrobe

BODY_VERSION = 1
_VALUES = {
    "intent": INTENTS,
    "reset": frozenset({"neutral"}),
    "gaze": frozenset({"left", "right", "center"}),
    "gesture": frozenset((*HEAD, *PILOTS)),
    "posture": frozenset({"sit", "stand", "rest"}),
    "movement": frozenset({"approach", "step_back", "stop"}),
}
R21_CAPABILITIES = frozenset({"intent", "reset", "gesture", "gaze", "posture"})
_PHASES = frozenset({"idle", "accepted", "started", "not_confirmed", "unavailable"})
_INSTANCE = re.compile(r"[A-Za-z0-9_-]{12,64}")
HAIRSTYLES = frozenset({"classic", "floral-long-bob"})
_REVISION = re.compile(r"[0-9a-f]{32}")


@dataclass(frozen=True)
class BodyCommand:
    kind: str
    value: str = "neutral"
    version: int = BODY_VERSION

    def __post_init__(self):
        if (type(self.version) is not int or self.version != BODY_VERSION
                or not isinstance(self.kind, str) or self.kind not in _VALUES
                or not isinstance(self.value, str) or self.value not in _VALUES[self.kind]):
            raise ValueError("unsupported semantic body command")

    def payload(self):
        return {"version": self.version, "kind": self.kind, "value": self.value}


@dataclass(frozen=True)
class BodyResult:
    status: str
    reason: str = ""

    def __post_init__(self):
        if (self.status not in ("accepted", "started", "confirmed", "unavailable",
                                "refused", "interrupted", "unknown")
                or not isinstance(self.reason, str)):
            raise ValueError("invalid body result")


class BodyBackend(Protocol):
    @property
    def body_version(self) -> int: ...
    @property
    def capabilities(self) -> frozenset[str]: ...
    async def dispatch(self, command: BodyCommand) -> BodyResult: ...


async def dispatch_body(backend: BodyBackend, command: BodyCommand):
    """Fail closed for unsupported gestures; never infer successful playback."""
    if type(command) is not BodyCommand:
        return BodyResult("refused", "invalid_command")
    try:
        version = getattr(backend, "body_version", None)
        capabilities = getattr(backend, "capabilities", None)
        dispatch = getattr(backend, "dispatch", None)
    except Exception:
        return BodyResult("refused", "incompatible_adapter")
    if (type(version) is not int or version != BODY_VERSION
            or type(capabilities) is not frozenset or not capabilities <= _VALUES.keys()
            or not callable(dispatch)):
        return BodyResult("refused", "incompatible_adapter")
    if command.kind not in capabilities:
        return BodyResult("unavailable", "unsupported_capability")
    try:
        result = await dispatch(command)
    except Exception:
        # The renderer may already have acted; never retry or switch bodies.
        # Cancellation is intentionally not swallowed.
        return BodyResult("unknown", "adapter_failure")
    if type(result) is not BodyResult:
        return BodyResult("unknown", "invalid_adapter_result")
    return result


class HairstyleSelection:
    """One current request and acknowledgment from the private mobile renderer.

    Persistence belongs to the mobile profile. A new runtime has no request
    and cannot overwrite a previously saved choice on its own.
    """

    def __init__(self, *, clock=time.monotonic):
        self.clock = clock
        self.style = None
        self.revision = None
        self.reported_at = None

    def current(self):
        return {"style": self.style, "revision": self.revision}

    def request(self, style, *, refresh=False):
        if not isinstance(style, str) or style not in HAIRSTYLES:
            raise ValueError("invalid hairstyle")
        if refresh or style != self.style:
            self.style = style
            self.revision = secrets.token_hex(16)
            self.reported_at = None
        return self.current()

    def acknowledge(self, style, revision):
        if (not isinstance(style, str) or style not in HAIRSTYLES
                or not isinstance(revision, str) or not _REVISION.fullmatch(revision)):
            raise ValueError("invalid hairstyle acknowledgment")
        if style != self.style or revision != self.revision:
            return False
        self.reported_at = self.clock()
        return True

    def observation(self):
        if self.style is None:
            return {"status": "inconnu", "style": None}
        if self.reported_at is None:
            return {"status": "demandé", "style": self.style}
        return {"status": "rapporté", "style": self.style,
                "age_seconds": round(max(0, self.clock() - self.reported_at))}


class RoomSelection:
    """The last confirmed room survives restarts. A pending request does not."""

    choices = frozenset(LANDMARKS)

    def __init__(self, store=None, *, clock=time.time):
        self.store, self.clock = store, clock
        self.room = self.revision = self.reported_at = None
        self._write = asyncio.Lock()
        self._restored = False
        if store is not None:
            with store.transaction() as db:
                db.execute("""CREATE TABLE IF NOT EXISTS jade_room (
                    slot INTEGER PRIMARY KEY CHECK(slot=1), room TEXT NOT NULL,
                    revision TEXT NOT NULL, updated REAL NOT NULL)""")
                row = db.execute("SELECT room, revision, updated FROM jade_room WHERE slot=1").fetchone()
            if row and row[0] in self.choices and _REVISION.fullmatch(str(row[1])):
                self.room, self.revision, self.reported_at = tuple(row)
                self._restored = True
        self.home = HomeLife(store, clock, self.room)

    def current(self):
        return {"room": self.room, "revision": self.revision}

    def request(self, room):
        if not isinstance(room, str) or room not in self.choices:
            raise ValueError("invalid room")
        self.room, self.revision = room, secrets.token_hex(16)
        self.reported_at = None
        self._restored = False
        return self.current()

    def observation(self):
        if self.room is None:
            return {"status": "inconnu", "room": None}
        if self.reported_at is None:
            return {"status": "demandé", "room": self.room}
        return {"status": "mémorisé" if self._restored else "rapporté", "room": self.room,
                "age_seconds": round(max(0, self.clock() - self.reported_at))}

    def _save(self, room, revision, now):
        with self.store.transaction() as db:
            db.execute("INSERT OR REPLACE INTO jade_room VALUES (1, ?, ?, ?)", (room, revision, now))

    async def report(self, request):
        """A manual choice supersedes any request. Null revision initializes an empty home."""
        if not isinstance(request, dict) or set(request) not in ({"room"}, {"room", "revision"}):
            raise ValueError("invalid room report")
        room, revision = request["room"], request.get("revision")
        if not isinstance(room, str) or room not in self.choices:
            raise ValueError("invalid room")
        if revision is not None and (not isinstance(revision, str) or not _REVISION.fullmatch(revision)):
            raise ValueError("invalid room revision")
        async with self._write:
            if "revision" not in request or (revision is None and self.revision is None):
                self.request(room)
                revision = self.revision
            elif (room, revision) != (self.room, self.revision):
                return {"status": "ignored"}
            now = self.clock()
            if self.store is not None:
                await asyncio.to_thread(self._save, room, revision, now)
            if revision != self.revision:  # Jade has chosen a new room during the write.
                return {"status": "ignored"}
            self.reported_at, self._restored = now, False
            await self.home.arrived(room)
            if revision != self.revision:
                return {"status": "ignored"}
            return {"status": "accepted", **self.current()}


class MotionStage:
    """Short-lived cues, claimed by a single browser frame sequence, never replayed."""
    available = {"gaze": ("left", "right", "center"), "gesture": HEAD,
                 "posture": ("rest",)}

    def __init__(self, body, *, clock=time.monotonic):
        self.body, self.clock = body, clock
        self._visible = OrderedDict()
        self._tracks = {}

    def _active(self):
        now = self.clock()
        for client, (thread, timestamp) in list(self._visible.items()):
            entry = self.body.entries.get(client)
            if not entry or now - timestamp > 6 or not entry[1]["visible"]:
                self._visible.pop(client, None)
                continue
            yield client, thread, entry[1]

    def _expire(self):
        for cue in self._tracks.values():
            if self.clock() - cue["issued"] > 8:
                for recipient, state in cue["clients"].items():
                    if state in ("pending", "accepted"):
                        cue["clients"][recipient] = "unknown"

    @staticmethod
    def _renderable(state, command):
        if command.kind == "gesture" and command.value in PILOTS and not state.get("jointMotion"):
            return False
        return command.kind in state.get("capabilities", ())

    def pulse(self, client, thread):
        if not isinstance(client, str) or not _INSTANCE.fullmatch(client) or not thread:
            return []
        self._expire()
        self._visible[client] = (thread, self.clock())
        self._visible.move_to_end(client)
        while len(self._visible) > 8:
            self._visible.popitem(last=False)
        result = []
        for cue in self._tracks.values():
            target = client, thread
            if cue["clients"].get(target) != "pending":
                continue
            entry = self.body.entries.get(client)
            if (not entry or not entry[1]["visible"] or
                    not self._renderable(entry[1], cue["command"])):
                cue["clients"][target] = "unavailable"
                continue
            # At-most-once claim. A lost HTTP response leaves an unknown
            # result rather than playing a stale second gesture.
            cue["clients"][target] = "accepted"
            item = {"id": cue["id"], "command": cue["command"].payload()}
            if cue.get("focus"):
                item["focus"] = cue["focus"]
            result.append(item)
        return result

    def request(self, incoming, command, *, focus=None):
        if (command.value not in self.available.get(command.kind, ())
                and not (command.kind == "gesture" and command.value in PILOTS)):
            return {"status": "indisponible", "reason": "unsupported_motion"}
        targets = {(client, thread): "pending" for client, thread, state in self._active()
                   if (incoming.platform != "mobile" or thread == incoming.channel)
                   and (not focus or state["model"] == "r21")
                   and self._renderable(state, command)}
        if not targets:
            return {"status": "indisponible", "reason": "no_visible_renderer"}
        cue = {"command": command, "id": secrets.token_hex(16),
               "issued": self.clock(), "clients": targets}
        response = {"status": "demandé", **command.payload(), "screens": len(targets)}
        if focus:
            cue["focus"] = focus
            response.update(object=focus["object"], room=focus["room"])
        self._tracks[command.kind] = cue
        return response

    def finish(self, client, thread, payload):
        if (not isinstance(payload, dict) or set(payload) != {"id", "status"}
                or not isinstance(payload["id"], str) or not _REVISION.fullmatch(payload["id"])
                or payload["status"] not in ("confirmed", "interrupted", "unavailable", "unknown")):
            raise ValueError("invalid motion result")
        self._expire()
        for cue in self._tracks.values():
            if cue["id"] == payload["id"] and cue["clients"].get((client, thread)) == "accepted":
                cue["clients"][client, thread] = payload["status"]
                return True
        return False

    def observation(self):
        self._expire()
        states = [state for _, _, state in self._active()]
        supported = {kind for state in states for kind in state.get("capabilities", ())}
        available = {k: list(v) for k, v in self.available.items() if k in supported}
        if any(state.get("jointMotion") for state in states):
            available["gesture"].extend(PILOTS)
        return {"available": available,
                "recent": [{**cue["command"].payload(), "results": list(cue["clients"].values()),
                            **({"object": cue["focus"]["object"], "room": cue["focus"]["room"]}
                               if cue.get("focus") else {}),
                            "age_seconds": round(self.clock() - cue["issued"], 1)}
                           for cue in self._tracks.values() if self.clock() - cue["issued"] < 90]}


class BodyObservations:
    """Latest owner-browser reports; volatile, bounded, never authorization.

    Visible clients refresh their state during presentation sync.
    An old browser report is not evidence that Jade is still visible.
    """
    def __init__(self, *, clock=time.monotonic, ttl=90.0):
        self.clock, self.ttl = clock, ttl
        self.entries = OrderedDict()
        self._fittings = {}

    def report(self, value, *, session=""):
        fields = {"version", "instance", "sequence", "model", "phase", "intent", "visible"}
        if (not isinstance(value, dict) or set(value) - {"capabilities", "wardrobe", "canDress", "jointMotion", "performance"} != fields
                or "canDress" in value and (value["canDress"] is not True or "wardrobe" not in value)
                or type(value["version"]) is not int or value["version"] != BODY_VERSION
                or not isinstance(value["instance"], str) or not _INSTANCE.fullmatch(value["instance"])
                or type(value["sequence"]) is not int or not 1 <= value["sequence"] <= 2**31 - 1
                or value["model"] not in ("r21", "jade-3d", "unavailable")
                or not isinstance(value["phase"], str) or value["phase"] not in _PHASES
                or not isinstance(value["intent"], str) or value["intent"] not in INTENTS
                or type(value["visible"]) is not bool
                or (value["model"] != "unavailable" and value["phase"] == "unavailable")
                or (value["model"] == "unavailable" and
                    (value["phase"] != "unavailable" or value["visible"] or value["intent"] != "neutral"))):
            raise ValueError("invalid body observation")
        # Additive v1 field. Old cached clients may report state but do not
        # prove which commands the renderer currently accepts.
        caps = value.get("capabilities")
        if "capabilities" in value and (
                type(caps) is not list or len(caps) > len(R21_CAPABILITIES)
                or any(type(cap) is not str or cap not in R21_CAPABILITIES for cap in caps)
                or len(set(caps)) != len(caps)
                or (value["model"] == "unavailable" and caps)):
            raise ValueError("invalid reported body capabilities")
        if "jointMotion" in value and (
                value["jointMotion"] is not True or value["model"] != "r21" or "gesture" not in (caps or [])):
            raise ValueError("invalid joint motion capability")
        if "performance" in value:
            act = value["performance"]
            if (not value.get("jointMotion") or not isinstance(act, dict)
                    or set(act) != {"value", "side", "status"} or type(act["value"]) is not str
                    or act["value"] not in (*HEAD, *PILOTS) or act["side"] not in SIDES
                    or act["status"] not in ("accepted", "started", "confirmed", "interrupted", "unavailable")):
                raise ValueError("invalid gesture observation")
        look = None
        if "wardrobe" in value:
            if value["model"] != "r21" or not value["visible"]:
                raise ValueError("no visible r21")
            look = Wardrobe.parse(value["wardrobe"])
        now = self.clock()
        key = value["instance"]
        if key in self.entries:
            prior_time, previous = self.entries[key]
            if value["sequence"] <= previous["sequence"]:
                return False
            # A fitting or withdrawal may arrive just after a facial expression.
            if (now - prior_time < .15 and previous.get("wardrobe") == look
                    and previous.get("canDress") == value.get("canDress")
                    and previous.get("jointMotion") == value.get("jointMotion")
                    and previous.get("performance") == value.get("performance")
                    and previous["visible"] == value["visible"]
                    and previous.get("session", "") == (session if look else "")):
                return False
        stored = dict(value)
        # Keep a bounded, local history of gestures actually rendered. A wardrobe
        # refresh or another face report must not count as a new movement.
        if value.get("jointMotion") and value["visible"]:
            at, prior = self.entries.get(key, (now, {}))
            if now - at <= self.ttl and prior.get("motion_session") == session:
                stored["recent_gestures"] = prior.get("recent_gestures", ())
            stored["motion_session"] = session
            action = value.get("performance")
            if action and action["status"] in ("started", "confirmed"):
                old = prior.get("performance") or {}
                duplicate = (old.get("value") == action["value"] and old.get("side") == action["side"]
                             and old.get("status") in ("started", "confirmed"))
                if not duplicate or not stored.get("recent_gestures"):
                    history = (*stored.get("recent_gestures", ()), action["value"])
                    stored["recent_gestures"] = history[-3:]
        if look is not None:
            stored.update(wardrobe=look, session=session, look_at=now)
        elif not value["visible"] and value["model"] != "jade-3d" and key in self.entries:
            # Opening Chat in landscape or switching to Discord can hide the stage.
            # Keep its last observation without refreshing its time or claiming visibility.
            previous = self.entries[key][1]
            if "wardrobe" in previous and previous["session"] == session:
                stored.update(wardrobe=previous["wardrobe"], session=session, look_at=previous["look_at"])
        if caps is not None:
            stored["capabilities"] = tuple(sorted(caps))
        self.entries[key] = (now, stored)
        self.entries.move_to_end(key)
        self._advance_fitting(key, stored)
        while len(self.entries) > 8:
            old, _ = self.entries.popitem(last=False)
            self._fittings.pop(old, None)
        return True

    def _advance_fitting(self, client, state):
        """Only an observed frame can confirm a change. A manual selection wins."""
        queue = self._fittings.get(client)
        if not queue:
            return
        look = state.get("wardrobe")
        command = queue[0]
        if (not state.get("canDress") or command["session"] != state.get("session")
                or self.clock() >= command["until"] or not look.local and any(c["after"].local_part() for c in queue)):
            self._fittings.pop(client, None)
            return
        if command["after"].fit_key() == look.fit_key():
            queue.pop(0)
        if not queue or queue[0]["before"] != look.fit_key():
            self._fittings.pop(client, None)

    def change_clothes(self, incoming, slot, item):
        state, _ = self.dressing_view(incoming)
        if state["status"] != "rapporté":
            return {"status": "indisponible", "reason": state["status"]}
        thread = incoming.channel if incoming.platform == "mobile" else ""
        pending = []
        count = ready = 0
        for client, (_, screen) in self.entries.items():
            if (not screen.get("canDress") or not screen.get("session") or not screen["wardrobe"].top
                    or thread and screen["session"] != thread or self.clock() - screen["look_at"] > self.ttl):
                continue
            self._advance_fitting(client, screen)
            queue = self._fittings.get(client, [])
            current = queue[-1]["after"] if queue else screen["wardrobe"]
            try:
                after = current.compose(slot, item)
            except LookupError:
                return {"status": "indisponible", "reason": "Local indisponible sur cet écran"}
            if current.fit_key() == after.fit_key():
                if queue:
                    count += 1
                else:
                    ready += 1
            elif len(queue) < 4:
                pending.append((client, queue, dict(id=secrets.token_hex(16), session=screen["session"],
                                until=self.clock()+12, before=current.fit_key(), after=after)))
                count += 1
        for client, queue, command in pending:
            self._fittings[client] = [*queue, command]
        if not (count or ready):
            return {"status": "indisponible", "reason": "Ouvrir la scène r21 sur une application à jour"}
        return {"status": "demandé" if count else "déjà porté", "screens": count or ready,
                "requested": after.labels()}

    def fitting(self, client, session):
        if not session or client not in self._fittings:
            return None
        self._advance_fitting(client, self.entries[client][1])
        queue = self._fittings.get(client)
        if queue and queue[0]["session"] == session:
            first = queue[0]
            return {"id": first["id"], "before": first["before"], "after": first["after"].fit_key()}
        return None

    def dressing_view(self, incoming=None):
        """Use the caller's mobile view, or a consensus for the other channels."""
        thread = incoming.channel if getattr(incoming, "platform", "") == "mobile" else ""
        now = self.clock()
        recent = [item for _, item in self.entries.values()
                  if "wardrobe" in item and now - item["look_at"] <= self.ttl
                  and (not thread or item["session"] == thread)]
        if not recent:
            return {"status": "inconnu"}, None
        active = [item for item in recent if item["visible"]]
        views = active or recent
        last = max(views, key=lambda item: item["look_at"])
        latest = last["wardrobe"]
        appearance = latest.appearance()
        if any(item["wardrobe"].appearance() != appearance for item in views):
            return {"status": "ambigu", "screens": len(views)}, None
        state = {"status": "rapporté" if active else "dernier affichage",
                 "age_seconds": round(max(0, now - last["look_at"]))}
        if any(self.fitting(view["instance"], view["session"]) for view in views):
            state["change_pending"] = "Changement demandé. Le rendu suivant reste à confirmer."
        return state, latest

    def wardrobe(self, incoming=None, *, local_card=None):
        state, look = self.dressing_view(incoming)
        if look is not None:
            state.update(look.describe(local_card))
        return state

    def snapshot(self):
        base = {"version": BODY_VERSION, "capabilities": [],
                "supported_capabilities": sorted(R21_CAPABILITIES),
                "source": "client_reported_r21", "unsupported": sorted(set(_VALUES) - R21_CAPABILITIES)}
        if not self.entries:
            return {**base, "status": "inconnu", "fresh_instances": 0}
        now = self.clock()
        fresh = [(at, item) for at, item in self.entries.values() if now - at <= self.ttl]
        if not fresh:
            at, _ = next(reversed(self.entries.values()))
            return {**base, "status": "périmé", "age_seconds": round(max(0, now - at)),
                    "fresh_instances": 0}
        # Concurrent browser tabs/devices do not imply one global body state.
        # Expose only aggregate counts, never browser IDs or a selected device.
        if len(fresh) > 1:
            return {**base, "status": "ambigu", "fresh_instances": len(fresh),
                    "visible_instances": sum(item["visible"] for _, item in fresh)}
        at, last = fresh[0]
        return {**base, "source": "client_reported_ar" if last["model"] == "jade-3d" else base["source"],
                "status": "rapporté", "age_seconds": round(max(0, now - at)),
                "fresh_instances": 1,
                "capabilities": list(last.get("capabilities", ())),
                **{k: last[k] for k in ("jointMotion", "performance", "recent_gestures") if k in last},
                "capability_status": "rapporté" if "capabilities" in last else "inconnu",
                **{k: last[k] for k in ("model", "phase", "intent", "visible")}}
