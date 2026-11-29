"""Trusted temporal metadata; never infer an hour from an incomplete historic date."""
from datetime import datetime, timezone
import re

_FULL_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")

def known_timestamp(value) -> str | None:
    if not isinstance(value, str) or not _FULL_TIME.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(
            timezone.utc).isoformat(timespec="microseconds")
    except (ValueError, OverflowError):
        return None

def display_timestamp(value) -> str:
    stamp = known_timestamp(value)
    return (datetime.fromisoformat(stamp).isoformat(timespec="seconds")
            if stamp else "inconnue")

def history_entry(role, content, observed_at=None, *, saved_at=None):
    entry = {"role": role, "content": content, "observed_at": known_timestamp(observed_at)}
    if saved_at is not None:
        entry["saved_at"] = known_timestamp(saved_at)
    return entry

def render_history(entry):
    """Add trusted temporal metadata at the model boundary; preserve raw text."""
    if "observed_at" not in entry and "saved_at" not in entry:
        return {"role": entry["role"], "content": entry["content"]}
    note = "Heure UTC observée : " + display_timestamp(entry.get("observed_at"))
    if "saved_at" in entry:
        note += " ; sauvegarde UTC : " + display_timestamp(entry.get("saved_at"))
    return {"role": entry["role"], "content": "[" + note + "]\n" + entry["content"]}

def memory_timestamp_note(item):
    result = "date=" + display_timestamp(item.get("created_at"))
    if item.get("level") == "1":
        result += (" ; utilisateur=" + display_timestamp(item.get("user_observed_at"))
                   + " ; Jade=" + display_timestamp(item.get("assistant_observed_at")))
    return result
