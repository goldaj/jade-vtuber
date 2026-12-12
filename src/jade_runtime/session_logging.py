"""Session-scoped diagnostics: readable IDE console and private detailed file.

One timestamped file is created for each Python process start. Detailed
conversation contents stay local and are never committed to Git.
"""
from __future__ import annotations

from contextvars import ContextVar
from datetime import datetime, timezone
import json
from .disclosure import redact_known, redact_text
import logging
import os
from pathlib import Path
import re
import sys
import traceback

_CONTEXT = ContextVar("jade_log_context", default={})
_SESSION_FILE: Path | None = None
_AUDIT = logging.getLogger("jade.audit")
_SUMMARY = logging.getLogger("jade.summary")

# Mirror only conversation diagnostics into the local operator console.
# Unrelated audit events (memory contents, SQL metadata, tool results) stay file-only.
_CONSOLE_AUDIT_EVENTS = frozenset({
    "input_selected", "reply_planned", "llm_raw", "openai_raw_response",
    "live_transcript_raw", "live_transcript_delta", "live_intent_selected", "live_intent_unavailable",
    "live_diagnostics_started", "live_provider_error", "discord_transport_input",
})
_PRIVATE_PAYLOAD_KEYS = frozenset({
    "authorization", "password", "passwd", "passphrase", "api_key",
    "access_token", "refresh_token", "client_secret", "secret", "token",
    "private_key", "encrypted_content", "audio", "audio_data",
})

_SECRET_PATTERNS = (
    re.compile(r"(?i)\bsk-[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"(?i)\bgh[pousr]_[A-Za-z0-9_]{12,}\b"),
    re.compile(r"(?i)(\bAuthorization\s*:\s*)([^\r\n]+)"),
    re.compile(r"(?i)(\b(?:api[_-]?key|password|client_secret|access_token|refresh_token|token)\b\s*[:=]\s*)([^\s,;}\]]+)"),
    re.compile(r"(?i)(\bBearer\s+)([A-Za-z0-9._~+/-]{8,})"),
    re.compile(r"(?i)(!jade-memoire\s+confirmer\s+)\S+"),
    re.compile(r"(?i)(!jade-action\s+(?:confirmer|annuler)\s+)[0-9]{8}(?![0-9])"),
    re.compile(r"(?i)(\b(?:confirme|annule)\s+l['’]action\s+)[0-9]{8}(?![0-9])"),
    re.compile(r"(?i)(\bcode\s+de\s+confirmation\s*(?:[:=]\s*)?)[0-9]{8}(?![0-9])"),
)


def redact(value: str) -> str:
    """Best-effort secret redaction. The file remains sensitive: keep it private."""
    if not isinstance(value, str):
        value = str(value)
    value = redact_known(value)
    for index, pattern in enumerate(_SECRET_PATTERNS):
        if index < 2:
            value = pattern.sub("[SECRET MASQUÉ]", value)
        else:
            value = pattern.sub(lambda match: match.group(1) + "[SECRET MASQUÉ]", value)
    return redact_text(value)


def exception_detail(error: BaseException) -> str:
    """Local traceback including causes hidden from clients by 'raise ... from None'."""
    seen = set()
    traces = []
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        trace = "".join(traceback.format_exception(error, chain=False)).rstrip()
        status = getattr(error, "status_code", None)
        if isinstance(status, int):
            trace += f" (HTTP {status})"
        traces.append(trace)
        error = error.__cause__ or error.__context__
    return redact("\nCaused by:\n".join(traces))


def _safe(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {redact(str(key)): ("[SECRET MASQUÉ]"
                    if str(key).casefold().replace("-", "_") in _PRIVATE_PAYLOAD_KEYS
                    else _safe(item)) for key, item in value.items()}
    if isinstance(value, (tuple, list, set, frozenset)):
        return [_safe(item) for item in value]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return redact(repr(value))


class _SafeFormatter(logging.Formatter):
    def format(self, record):
        formatted = super().format(record)
        # event()/summary() already sanitize the structured payload before JSON
        # encoding. Redacting the serialized JSON again can corrupt its syntax.
        return formatted if getattr(record, "jade_structured", False) else redact(formatted)


class _ConsoleFilter(logging.Filter):
    def filter(self, record):
        kind = getattr(record, "jade_event_type", "")
        if record.name == "jade.audit":
            return kind in _CONSOLE_AUDIT_EVENTS
        if record.name == "jade.summary" and kind in _CONSOLE_AUDIT_EVENTS:
            return False  # The detailed event replaces its console summary.
        return record.name != "jade.conversation"


def start_session_logging(directory: str | Path | None = None) -> Path:
    """Attach one console and one file handler, without truncating older sessions."""
    global _SESSION_FILE
    if _SESSION_FILE is not None:
        return _SESSION_FILE
    folder = (Path(directory) if directory is not None
              else Path(__file__).resolve().parents[2] / "logs" / "sessions")
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d_%H-%M-%S_%f%z")
    filepath = folder / f"jade_{stamp}_pid-{os.getpid()}.log"
    file_handler = logging.FileHandler(filepath, mode="x", encoding="utf-8")
    try:
        os.chmod(filepath, 0o600)
    except OSError:
        pass  # Windows ACLs remain controlled by the current user.
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(_SafeFormatter(
        "%(asctime)s %(levelname)-7s %(name)s %(message)s"))

    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(_SafeFormatter(
        "%(asctime)s %(levelname)-7s %(name)s %(message)s"))
    console_handler.addFilter(_ConsoleFilter())

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(file_handler)
    root.addHandler(console_handler)
    logging.captureWarnings(True)
    _SESSION_FILE = filepath
    summary("session_started", log_file=str(filepath), pid=os.getpid())
    event("session_started", log_file=str(filepath), pid=os.getpid())
    return filepath


def session_file() -> Path | None:
    return _SESSION_FILE


def bind_turn(turn: int, incoming):
    return _CONTEXT.set({
        "turn": turn,
        "source_platform": incoming.platform,
        "source_channel": incoming.channel,
    })


def reset_turn(token) -> None:
    _CONTEXT.reset(token)

def current_turn_id() -> int | None:
    """Current diagnostic correlation only; never a delivery authority."""
    value = _CONTEXT.get().get("turn")
    return value if type(value) is int and value >= 0 else None


def event(event_type: str, **fields) -> None:
    """Detailed JSON line; structured fields may safely include 'name'."""
    payload = {"event": event_type, **_CONTEXT.get(), **fields}
    _AUDIT.info("%s", json.dumps(_safe(payload), ensure_ascii=False, separators=(",", ":")),
                extra={"jade_event_type": event_type, "jade_structured": True})


def summary(event_type: str, **fields) -> None:
    """Concise console event, accepting ordinary 'name' metadata fields."""
    payload = {"event": event_type, **fields}
    _SUMMARY.info("%s", json.dumps(_safe(payload), ensure_ascii=False, separators=(",", ":")),
                  extra={"jade_event_type": event_type, "jade_structured": True})
