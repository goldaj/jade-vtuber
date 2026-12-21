"""Local context accounting. No request bodies or model thoughts in the dashboard."""
from __future__ import annotations

from collections import Counter, OrderedDict, deque
from contextvars import ContextVar
from datetime import datetime, timezone
import hashlib
import json
import logging
import math
import os
from threading import RLock
import time
import uuid

from .context_assets import BPE_FILE, cache_dir, verified

LOG = logging.getLogger("jade.context")

# Local policy, independent of the provider's context window. Unused shares
# return to the turn. Reasoning and visible text share one API output cap.
SHARES = {
    "identity": 8, "contract": 5, "supervised": 8, "recent": 14,
    "memory": 7, "core": 6, "traits": 3, "user": 10, "working": 3,
    "tools": 5, "results": 8, "harness": 3, "reasoning": 8,
    "reply": 7, "margin": 5,
}
DEFAULT_BUDGET = 16_384
# The initial selector stays small. Follow-up calls also carry schemas, source
# excerpts and provider items that do not exist at selection time.
TOOL_BUDGET = 65_536
DEFAULT_OUTPUT = 4_096
MIN_OUTPUT_RESERVE = 2_048  # Keep the original reserve even on a very full turn.
MAX_WIRE_BYTES = 4 * TOOL_BUDGET
CURRENT: ContextVar[TurnPlan | None] = ContextVar("jade_turn_plan", default=None)
_encoding = None
_counts = OrderedDict()
_count_lock = RLock()


def load_counter():
    """Never start a tokenizer download on the conversation path."""
    global _encoding
    if _encoding is not None:
        return True
    root = cache_dir()
    location = os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(root / "tokenizer"))
    if not location or not verified(root, BPE_FILE) or (
            os.path.realpath(location) != os.path.realpath(root / "tokenizer")):
        return False
    try:
        import tiktoken
        _encoding = tiktoken.get_encoding("o200k_base")
        return True
    except Exception:
        LOG.warning("Compteur indisponible, estimation UTF-8", exc_info=True)
        return False


def count(text: str) -> int:
    if _encoding is not None:
        # A turn and its tool continuations reuse the same large sections.
        # Only a one-way digest and the length are cached, never prompt text.
        if len(text) < 70:
            return len(_encoding.encode_ordinary(text))
        key = hashlib.sha256(text.encode()).digest()
        with _count_lock:
            if key in _counts:
                _counts.move_to_end(key)
                return _counts[key]
        # Bound the CPU cost of very long runs without word boundaries.
        amount = sum(len(_encoding.encode_ordinary(text[i:i+4096]))
                     for i in range(0, len(text), 4096))
        with _count_lock:
            _counts[key] = amount
            if len(_counts) > 1024:
                _counts.popitem(last=False)
        return amount
    # Approximation for the dashboard. There is also a separate byte ceiling.
    return (len(text.encode("utf-8")) + 2) // 3


def size(text: str) -> int:
    """Budget units. Include a lower bound for long compressible inputs."""
    return max(count(text), (len(text.encode("utf-8")) + 3) // 4)


def wire(data) -> str:
    def export(value):
        if hasattr(value, "model_dump"):
            return value.model_dump(mode="json", exclude_none=True)
        return vars(value)
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), default=export)


def fingerprint(value) -> str:
    return hashlib.blake2s(str(value).encode(), digest_size=5).hexdigest()


def field(item, name, default=None):
    if isinstance(item, dict):
        return item.get(name, default)
    return getattr(item, name, default)


def _nonnegative(value):
    return value if type(value) is int and value >= 0 else None


class ContextJournal:
    """A bounded, process-local view shared by all transports of one Dialogue."""

    def __init__(self, capacity=40):
        self._snapshots = deque(maxlen=capacity)
        self._lock = RLock()
        self._errors = {}
        self._refs = {}

    def begin(self, source, mode="classic", *, output_tokens=DEFAULT_OUTPUT, limit=None, model=""):
        if type(output_tokens) is not int:
            output_tokens = DEFAULT_OUTPUT
        if not isinstance(model, str):
            model = ""
        adaptive = limit is None and mode not in ("live", "analysis")
        if limit is None:
            limit = DEFAULT_BUDGET
        with self._lock:
            errors = self._errors.get(model, ())
            # Adapt conservatively to observed positive estimation errors.
            extra = min(limit // 8, max(errors, default=0))
        return TurnPlan(self, source, mode, output_tokens, limit, model, extra, adaptive=adaptive)

    def publish(self, plan):
        data = plan.snapshot()
        with self._lock:
            if len(self._snapshots) == self._snapshots.maxlen:
                self._refs.pop(self._snapshots[-1]["key"], None)
            self._refs[plan.receipt_id] = dict(plan.feedback_refs)
            self._snapshots.appendleft(data)

    def references(self, key):
        with self._lock:
            return dict(self._refs.get(key, {}))

    def update_live(self, key, *, usage=None, changes=None, count_event=None):
        if not key:
            return
        with self._lock:
            row = next((r for r in self._snapshots if r["key"] == key and r["mode"] == "live"), None)
            if row is None:
                return
            native = row["native"]
            if count_event:
                events = row["events"]
                events[count_event] = events.get(count_event, 0) + 1
            if changes:
                native.update(changes)
            if not isinstance(usage, dict):
                return
            seconds, active, paused = (usage.get(n) for n in ("seconds", "active_seconds", "paused_seconds"))
            def valid(n):
                return type(n) in (float, int) and 0 <= n <= 31536000 and math.isfinite(n)
            if not valid(seconds) or seconds < native.get("seconds", 0):
                return
            if seconds > native.get("seconds", 0):
                # A later duration without a breakdown cannot inherit an old price.
                for key in ("active", "paused", "rate_date"):
                    native.pop(key, None)
                row["cost_usd"] = None
            native["seconds"] = seconds
            if valid(active) and valid(paused) and abs(seconds - active - paused) <= 1:
                from .live_usage import ACTIVE_USD_PER_MINUTE, STANDBY_USD_PER_MINUTE, RATE_DATE
                native.update(active=active, paused=paused, rate_date=RATE_DATE)
                row["cost_usd"] = round((active * float(ACTIVE_USD_PER_MINUTE)
                                         + paused * float(STANDBY_USD_PER_MINUTE)) / 60, 6)

    def calibrate(self, model, error):
        with self._lock:
            self._errors.setdefault(model, deque(maxlen=24)).append(max(0, error))

    def view(self, *, index=0, key=""):
        with self._lock:
            latest = list(self._snapshots)
        if key:
            index = next((i for i, r in enumerate(latest) if r["key"] == key), -1)
        return {
            "turns": [{k: s[k] for k in ("key", "at", "source", "mode", "status", "estimate")}
                      for s in latest],
            "turn": latest[index] if 0 <= index < len(latest) else None,
            "counter": "o200k_base" if _encoding is not None else "utf8",
        }


class TurnPlan:
    def __init__(self, journal, source, mode, output_tokens, limit, model, extra, *, adaptive=False):
        self.journal, self.source, self.mode, self.model = journal, source, mode, model
        self.limit = limit
        self.adaptive = adaptive
        self.targets = {key: limit * share // 100 for key, share in SHARES.items()}
        self.margin = self.targets["margin"] + extra
        self.output = output_tokens
        if mode == "live":
            self.output = self.margin = 0  # Native input and instructions have separate limits.
        else:
            self.targets["reasoning"] = output_tokens * 8 // 15
            self.targets["reply"] = output_tokens - self.targets["reasoning"]
        self.targets["margin"] = self.margin
        self.available = limit - self.output - self.margin
        self.parts = {key: Counter() for key in SHARES}
        self.details = []
        self.requests = []
        self.events = Counter()
        self.omitted = {}
        self.tools = []
        self.native = {}
        self.elapsed = 0.0
        self.started = time.perf_counter()
        self.status = "ok"
        self.pages = {}
        self.actions = set()
        self.operations = set()
        self.roles = []
        self.memory_refs = {}
        self.receipt_id = uuid.uuid4().hex
        self.feedback_refs = {}
        self.consulted = {}
        self.semantic = "off"
        self.published = False

    def expand_for_tools(self):
        """Lend space to this turn only. Never select extra history to fill it."""
        if not self.adaptive or self.limit >= TOOL_BUDGET:
            return
        extra = TOOL_BUDGET - self.limit
        self.limit = TOOL_BUDGET
        margin = extra * SHARES["margin"] // 100
        self.margin += margin
        self.targets["margin"] = self.margin
        self.targets["results"] += extra - margin
        self.available = self.limit - self.output - self.margin
        self.events["tool_budget_expanded"] += 1

    def fit_required(self, text):
        """Only lend output above the usual reserve, after optional inputs."""
        if fits(text, self.available):
            return True
        if self.output <= MIN_OUTPUT_RESERVE or len(text.encode()) > MAX_WIRE_BYTES:
            return False
        necessary = size(text)
        if necessary > self.limit - self.margin - MIN_OUTPUT_RESERVE:
            return False
        # Account for any change of the serialized max_output_tokens field.
        new_output = max(MIN_OUTPUT_RESERVE, self.limit - self.margin - necessary - 8)
        self.events["output_lent"] += self.output - new_output
        self.output = new_output
        self.available = self.limit - self.output - self.margin
        self.targets["reasoning"] = self.output * 8 // 15
        self.targets["reply"] = self.output - self.targets["reasoning"]
        return True

    def track(self, group, offered, kept=None, *, reason="", label="", score=None, quantity=1):
        kept = offered if kept is None else kept
        before = count(offered) if isinstance(offered, str) else offered
        used = count(kept) if isinstance(kept, str) else kept
        row = self.parts[group]
        row.update(before=before, kept=used,
                   selected=quantity if used else 0, discarded=quantity if not used else 0)
        if isinstance(kept, str):
            row["bytes"] += len(kept.encode())
        if reason and len(self.details) < 80:
            detail = {"group": group, "reason": reason, "label": label,
                      "selected": bool(used), "tokens": used, "offered": before}
            if score is not None:
                detail["score"] = round(score, 3)
            self.details.append(detail)

    def request(self, text, *, image_units=0):
        self.requests.append({"estimate": count(text) + image_units, "bytes": len(text.encode())})

    def usage(self, usage):
        if not self.requests or usage is None:
            return
        req = self.requests[-1]
        if "input" in req:
            return
        req.update(
            input=_nonnegative(field(usage, "input_tokens")),
            output=_nonnegative(field(usage, "output_tokens")),
            cached=_nonnegative(field(field(usage, "input_tokens_details"), "cached_tokens")),
            reasoning=_nonnegative(field(field(usage, "output_tokens_details"), "reasoning_tokens")),
        )
        if req["input"] is not None:
            self.journal.calibrate(self.model, req["input"] - req["estimate"])

    def planned(self):
        self.elapsed += (time.perf_counter() - self.started) * 1000

    def finish(self, *, failed=False):
        if self.published:
            return
        self.published = True
        if failed and self.status == "ok":
            self.status = "interrompu"
        self.journal.publish(self)
        # A deferred write can inherit the task context. Release per-call
        # data immediately instead of retaining a large result until it ends.
        self.pages.clear()
        self.consulted.clear()
        self.memory_refs.clear()
        LOG.info("Contexte canal=%s mode=%s statut=%s estimation=%d réserve=%d appels=%d préparation_ms=%.1f",
                 self.source, self.mode, self.status, self.estimate, self.output,
                 len(self.requests), self.elapsed)

    @property
    def estimate(self):
        return (self.requests[-1]["estimate"] if self.requests
                else sum(r["kept"] for r in self.parts.values()))

    def snapshot(self):
        parts = {k: {"target": self.targets[k], **v} for k, v in self.parts.items()}
        for key, amount in self.omitted.items():
            parts[key]["kept"] = max(0, parts[key].get("kept", 0) - amount)
        saved = sum(max(0, p.get("before", 0) - p.get("kept", 0)) for p in parts.values())
        return {
            "key": self.receipt_id, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": self.source, "mode": self.mode, "model": self.model,
            "status": self.status, "limit": self.limit, "available": self.available,
            "margin": self.margin, "output_cap": self.output, "estimate": self.estimate,
            "saved": saved, "parts": parts, "choices": list(self.details),
            "tools": sorted(self.actions), "catalog": self.tools, "requests": [dict(r) for r in self.requests],
            "operations": sorted(self.operations),
            "native": dict(self.native), "timings_ms": round(self.elapsed, 2),
            "events": dict(self.events), "semantic": self.semantic,
            "cost_usd": self.native.get("cost_usd"),
        }


class ContextOverflow(ValueError):
    """No safe packing exists for the mandatory content of this call."""


def fits(text, allowed):
    return len(text.encode()) <= min(MAX_WIRE_BYTES, 4 * allowed) and size(text) <= allowed
