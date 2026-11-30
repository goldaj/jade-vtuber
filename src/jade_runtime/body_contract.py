"""Semantic incarnation boundary. The renderer owns timing and physical state.

A body command is not a GPU parameter, animation path or success assertion.
The only maintained concrete body is r21 mobile. Other semantic commands are
contract vocabulary for future adapters, never silently mapped to r20.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import re
import time
from typing import Protocol

from .intent_engine import INTENTS

BODY_VERSION = 1
_VALUES = {
    "intent": INTENTS,
    "reset": frozenset({"neutral"}),
    "gaze": frozenset({"left", "right", "center"}),
    "gesture": frozenset({"wave", "nod", "shake_head"}),
    "posture": frozenset({"sit", "stand", "rest"}),
    "movement": frozenset({"approach", "step_back", "stop"}),
}
R21_CAPABILITIES = frozenset({"intent", "reset"})
_PHASES = frozenset({"idle", "accepted", "started", "not_confirmed", "unavailable"})
_INSTANCE = re.compile(r"[A-Za-z0-9_-]{12,64}")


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


class BodyObservations:
    """Latest owner-browser reports; volatile, bounded, never authorization.

    No telemetry loop: browser reports only semantic transitions or login.
    An old browser report is not evidence that Jade is still visible.
    """
    def __init__(self, *, clock=time.monotonic, ttl=90.0):
        self.clock, self.ttl = clock, ttl
        self.entries = OrderedDict()

    def report(self, value):
        fields = {"version", "instance", "sequence", "model", "phase", "intent", "visible"}
        if (not isinstance(value, dict) or set(value) not in (fields, fields | {"capabilities"})
                or type(value["version"]) is not int or value["version"] != BODY_VERSION
                or not isinstance(value["instance"], str) or not _INSTANCE.fullmatch(value["instance"])
                or type(value["sequence"]) is not int or not 1 <= value["sequence"] <= 2**31 - 1
                or value["model"] not in ("r21", "unavailable")
                or not isinstance(value["phase"], str) or value["phase"] not in _PHASES
                or not isinstance(value["intent"], str) or value["intent"] not in INTENTS
                or type(value["visible"]) is not bool
                or (value["model"] == "r21" and value["phase"] == "unavailable")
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
        now = self.clock()
        key = value["instance"]
        if key in self.entries:
            prior_time, previous = self.entries[key]
            if value["sequence"] <= previous["sequence"]:
                return False
            if now - prior_time < .15:
                return False
        stored = dict(value)
        if caps is not None:
            stored["capabilities"] = tuple(sorted(caps))
        self.entries[key] = (now, stored)
        self.entries.move_to_end(key)
        while len(self.entries) > 8:
            self.entries.popitem(last=False)
        return True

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
        return {**base, "status": "rapporté", "age_seconds": round(max(0, now - at)),
                "fresh_instances": 1,
                "capabilities": list(last.get("capabilities", ())),
                "capability_status": "rapporté" if "capabilities" in last else "inconnu",
                **{k: last[k] for k in ("model", "phase", "intent", "visible")}}
