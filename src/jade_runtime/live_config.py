"""Mobile Live defaults and transport limits, independent of classic STT/TTS."""
from __future__ import annotations

from dataclasses import dataclass, field
import math
import os
from pathlib import Path
from typing import Callable

from .gestures import questions as gesture_questions
from .intent_engine import INTENT_CATALOG_PROMPT, INTENT_DISPLAY_NAMES
from .live_voice import LIVE_VOICE_STYLE_PROMPTS, LiveVoice
from .voice_identity import live_voice
from .discord_config import is_discord_enabled


DECISION_QUESTION = "jade_intent"
MAX_INSTRUCTION_BYTES = 16_384


def mobile_expression_triggers() -> list[dict]:
    """Face and body share the native Live request and transcript evidence."""
    prompts = {
        "session.input_transcript.delta": (
            "Quelle intention Jade exprimerait-elle en répondant aux paroles entendues ? "
            "Choisis le registre de sa réaction et respecte une demande de démonstration. "
            "Utilise pending tant que les mots sont incomplets ou le sens incertain."
        ),
        "session.output_transcript.delta": (
            "Quelle intention Jade exprime-t-elle dans ses propres paroles en cours ? "
            "Interprète les mots dans leur contexte, y compris une démonstration demandée. "
            "Utilise pending si le fragment ne permet pas encore de choisir."
        ),
    }
    triggers = []
    for source, prompt in prompts.items():
        choices = [{"value": key, "description": name} for key, name in INTENT_DISPLAY_NAMES.items()]
        choices.append({"value": "pending", "description": "Attendre des mots plus précis"})
        question = {"type": "choice", "name": DECISION_QUESTION, "instructions": prompt, "choices": choices}
        triggers.append({"type": "decisions", "event_type": source, "decisions": {"questions": [question, *gesture_questions()]}})
    return triggers


def _default_db_path() -> str:
    # Keep the deployed filename so previous usage records remain readable.
    # Its historical name no longer denotes a financial admission policy.
    if os.name == "nt" and Path("D:/").is_dir():
        return "D:/Jade/private/jade-live-budget.sqlite3"
    return str(Path.home() / ".jade" / "jade-live-budget.sqlite3")


def _bool(value: object) -> bool:
    normalized = str(value).strip().lower()
    if normalized in ("1", "true", "yes"):
        return True
    if normalized in ("0", "false", "no", ""):
        return False
    raise ValueError("Live boolean settings must be true/false or 1/0")


@dataclass(frozen=True)
class LiveConfig:
    enabled: bool = True
    mobile_enabled: bool = True
    discord_enabled: bool = field(default_factory=is_discord_enabled)
    model: str = "gpt-live-1.1"
    voice: str = "brise"
    voice_id: str = ""
    heartbeat_seconds: float = 2.0
    lease_seconds: float = 5.0
    idle_standby_seconds: int = 8
    idle_close_seconds: float = 30.0
    opening_timeout_seconds: float = 8.0
    close_timeout_seconds: float = 5.0
    muted_drain_seconds: float = 15.0
    max_session_seconds: float = 600.0
    max_starts_per_minute: int = 3
    max_delegations_per_session: int = 12
    usage_db_path: str = field(default_factory=_default_db_path)
    session_db_path: str = ""
    voice_style: str = ""

    @classmethod
    def from_env(cls, getter: Callable[[str, str], object]) -> "LiveConfig":
        def get(name: str, default: object) -> str:
            return str(getter(name, str(default))).strip()

        cfg = cls(
            enabled=_bool(get("JADE_LIVE_ENABLED", "true")),
            mobile_enabled=_bool(get("JADE_MOBILE_LIVE_ENABLED", "true")),
            discord_enabled=is_discord_enabled(),
            model=get("JADE_LIVE_MODEL", "gpt-live-1.1"),
            voice=get("JADE_LIVE_VOICE", "brise"),
            voice_id=get("JADE_LIVE_VOICE_ID", ""),
            voice_style=get("JADE_LIVE_VOICE_STYLE", ""),
            heartbeat_seconds=float(get("JADE_LIVE_HEARTBEAT_SECONDS", 2)),
            lease_seconds=float(get("JADE_LIVE_LEASE_SECONDS", 5)),
            idle_standby_seconds=int(get("JADE_LIVE_IDLE_STANDBY_SECONDS", 8)),
            idle_close_seconds=float(get("JADE_LIVE_IDLE_CLOSE_SECONDS", 30)),
            opening_timeout_seconds=float(get("JADE_LIVE_OPENING_TIMEOUT_SECONDS", 8)),
            close_timeout_seconds=float(get("JADE_LIVE_CLOSE_TIMEOUT_SECONDS", 5)),
            muted_drain_seconds=float(get("JADE_LIVE_MUTED_DRAIN_SECONDS", 15)),
            max_session_seconds=float(get("JADE_LIVE_MAX_SESSION_SECONDS", 600)),
            max_starts_per_minute=int(get("JADE_LIVE_MAX_STARTS_PER_MINUTE", 3)),
            max_delegations_per_session=int(get("JADE_LIVE_MAX_DELEGATIONS_PER_SESSION", 12)),
            # Only the old path is retained as a migration alias. Former daily,
            # monthly and backend amounts are intentionally never read.
            usage_db_path=(get("JADE_LIVE_USAGE_DB_PATH", "")
                           or get("JADE_LIVE_BUDGET_DB_PATH", "") or _default_db_path()),
            session_db_path=get("JADE_LIVE_SESSION_DB_PATH", ""),
        )
        cfg.validate()
        return cfg

    def validate(self) -> None:
        if any(type(value) is not bool for value in
               (self.enabled, self.mobile_enabled, self.discord_enabled)):
            raise ValueError("invalid Live feature flag")
        if self.model not in ("gpt-live-1", "gpt-live-1.1"):
            raise ValueError("Live requires a documented Live model, not a Realtime TTS model")
        LiveVoice(self.voice, self.voice_id).validate()
        if self.voice_style not in ("", *LIVE_VOICE_STYLE_PROMPTS):
            raise ValueError("unsupported JADE_LIVE_VOICE_STYLE")
        if self.voice_style and not self.voice_id:
            raise ValueError("JADE_LIVE_VOICE_STYLE requires JADE_LIVE_VOICE_ID")
        bounds = {
            "heartbeat_seconds": (0.5, 10), "lease_seconds": (1, 30),
            "idle_close_seconds": (5, 300), "opening_timeout_seconds": (1, 30),
            "close_timeout_seconds": (1, 30), "muted_drain_seconds": (0, 60),
            "max_session_seconds": (15, 3600),
        }
        for name, (low, high) in bounds.items():
            value = getattr(self, name)
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value) or not low <= value <= high):
                raise ValueError(f"invalid Live {name}")
        if self.lease_seconds <= 2 * self.heartbeat_seconds:
            raise ValueError("Live lease must exceed two heartbeat intervals")
        if (type(self.idle_standby_seconds) is not int
                or not 5 <= self.idle_standby_seconds <= 60):
            raise ValueError("Live standby timeout must be an integer between 5 and 60")
        if self.idle_close_seconds <= self.idle_standby_seconds:
            raise ValueError("Live idle close must follow the standby timeout")
        for name, maximum in (("max_starts_per_minute", 10),
                              ("max_delegations_per_session", 100)):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError(f"invalid Live {name}")
        repo_root = Path(__file__).resolve().parents[2]
        for value in (self.usage_db_path, self.session_db_path):
            if not value:
                if value == self.usage_db_path:
                    raise ValueError("Live usage requires a private SQLite path")
                continue
            path = Path(value).expanduser()
            if (not path.is_absolute() or path.suffix != ".sqlite3"
                    or path.resolve().is_relative_to(repo_root)):
                raise ValueError("Live state must use an absolute private SQLite path outside Git")

    def preflight(self, api_key_present: bool = False,
                  discord_adapter_available: bool = True) -> dict:
        """Diagnostic only: no environment/secret reads, I/O or paid requests."""
        self.validate()
        reasons = []
        if not self.enabled:
            reasons.append("live_disabled")
        if not self.mobile_enabled:
            reasons.append("mobile_live_disabled")
        if not api_key_present:
            reasons.append("api_key_missing")
        discord_reason = ("discord_live_disabled" if not self.discord_enabled else
                          "discord_adapter_unavailable" if not discord_adapter_available else
                          "api_key_missing" if not api_key_present else "ready")
        return {"available": not reasons, "reasons": reasons, "model": self.model,
                "voice": LiveVoice(self.voice, self.voice_id).public_status(),
                "discord": {"enabled": self.discord_enabled,
                            "available": discord_reason == "ready", "reason": discord_reason,
                            "monthly_policy_required": True}}

    def render_instructions(self, instructions: str) -> str:
        """Use the same voice, intent and pace overhead for planning and sending."""
        mapping = live_voice(self.voice, self.voice_id, self.voice_style)
        sections = [instructions] if instructions else []
        sections.append(INTENT_CATALOG_PROMPT)
        sections.extend(mapping.instruction_sections())
        if "Débit vocal supervisé prioritaire" in instructions:
            sections.append("La correction de débit vocal supervisée active prévaut sur le débit "
                            "de base du profil vocal et les indications de rythme liées aux émotions.")
        return "\n\n".join(sections)

    def session_config(self, *, instructions: str = "", input: list | None = None,
                       expression_decisions: bool = False) -> dict:
        """Trusted server configuration; the mobile never chooses these settings."""
        self.validate()
        mapping = live_voice(self.voice, self.voice_id, self.voice_style)
        session = {
            "model": self.model,
            "audio": {"output": {"voice": mapping.api_voice()}},
            "delegation": {"type": "client", "acknowledgement_delay_ms": 800},
            "store": False,
            "wake_policy": {"type": "speech"},
            "idle_timeout_s": self.idle_standby_seconds,
            "client": {"data_channel": {
                "allowed_client_events": [],
                "allowed_server_events": [
                    {"type": "session.started"}, {"type": "session.resumed"},
                    {"type": "session.paused"}, {"type": "session.closed"},
                ],
            }},
            "input": input if input is not None else [],
        }
        if expression_decisions:
            session["triggers"] = mobile_expression_triggers()
        session["instructions"] = self.render_instructions(instructions)
        if len(session["instructions"].encode("utf-8")) > MAX_INSTRUCTION_BYTES:
            raise ValueError("Live instructions and vocal delivery exceed the conservative instruction budget")
        return session
