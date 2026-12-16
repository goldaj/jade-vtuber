"""Observe attached transports on demand, without calling any external provider."""
from datetime import datetime, timezone
import re


def _check(obj, method):
    """Unknown differs from a transport that reports being disconnected."""
    callback = getattr(obj, method, None)
    if callable(callback):
        result = callback()
        return result if type(result) is bool else None
    return None


def _code(value):
    return value if isinstance(value, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,62}", value) else "unknown"


def _voice(bridge):
    connection = getattr(bridge, "connection", None)
    connected = _check(connection, "is_connected")
    if connection is None or connected is False:
        return {"connected": False, "mode": "offline"}
    live = getattr(bridge, "live", None)
    result = {"connected": connected,
              "receiver": _check(connection, "is_listening"), "playing": _check(connection, "is_playing")}
    if live is None:
        return {**result, "mode": "classic", "reason": "live_adapter_unavailable"}
    current = live.mobile_status()
    state = current.get("state")
    result["mode"] = state if state in ("ready", "active", "classic", "offline", "stream") else "unknown"
    if state == "classic":
        result["reason"] = _code(current.get("reason"))
    return result


def _mobile(manager, *, owner=None):
    if owner is None:
        from .mobile_live import OWNER
        owner = OWNER
    current = manager.local_capabilities(owner)
    state = current["state"]
    return {"available": current["available"], "reason": _code(current["reason"]),
            "mode": _code(state["mode"]) if current["mode_observed"] else "unknown",
            "lease": _code(state["lease_state"]),
            "session": _code(state["session_state"]), "last_event": _code(state["reason"]),
            "idle_close_seconds": current["idle_close_seconds"]}


def observe_channels(*, discord=None, voice=None, mobile=None, live=None, twitch=None, avatar=None):
    """Read each connection independently. Never return private handles or participant data."""
    result = {"observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    for label, component, read in (
        ("discord_text", discord, lambda d: {"ready": _check(d.client, "is_ready") if d.client else False}),
        ("discord_voice", voice, _voice),
        ("mobile_server", mobile, lambda g: {"serving": g.serving}),
        ("mobile_live", live, _mobile),
        ("twitch", twitch, lambda c: {"socket_open": c.writer is not None and not c.writer.is_closing(),
                                      "send_enabled": bool(c.send_enabled)}),
        ("avatar_windows", avatar, lambda a: {"process_running": a.process is not None and
                                             a.process.returncode is None}),
    ):
        if component is None:
            result[label] = {"state": "not_started"}
            continue
        try:
            result[label] = read(component)
        except Exception:
            result[label] = {"state": "unknown"}
    return result
