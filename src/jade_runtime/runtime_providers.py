"""Explicit composition seam for isolated provider substitutions.

The normal CLI still selects the original adapters. Explicit factories are a
programmatic integration/test interface, never a fallback or a model switch.
Factories must be constructed with isolated data when used with test doubles.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import inspect
from pathlib import Path
import re
from typing import Callable, TYPE_CHECKING

from .provider_contracts import (ChatBackend, SpeechBackend, DiscordLiveBackend,
                                 SpendBackend, PCMActivityBackend)

if TYPE_CHECKING:
    from .config import Settings
    from .live_provider import LiveProvider
    from .web_search import SearchProvider


@dataclass(frozen=True)
class RuntimeProviders:
    chat: Callable[[Settings], ChatBackend]
    speech: Callable[[Settings], SpeechBackend] | None = None
    web: Callable[[Settings], SearchProvider] | None = None
    mobile_live: Callable[[Settings], LiveProvider] | None = None
    discord_live: Callable[[Settings], DiscordLiveBackend] | None = None
    spend: Callable[[Settings], SpendBackend] | None = None
    pcm_activity: Callable[[Settings], PCMActivityBackend] | None = None
    live_namespace: str | None = None

    def validate(self, *, speech_required: bool, web_required: bool) -> None:
        if not callable(self.chat):
            raise ValueError("explicit chat factory required")
        if speech_required and not callable(self.speech):
            raise ValueError("explicit speech factory required for active voice routes")
        if web_required and not callable(self.web):
            raise ValueError("explicit web factory required for enabled search")
        if (self.discord_live is None) != (self.spend is None):
            raise ValueError("Discord Live requires an explicit matching spend collector")
        if self.mobile_live is not None or self.discord_live is not None:
            if not isinstance(self.live_namespace, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", self.live_namespace):
                raise ValueError("explicit Live providers require a separate state namespace")
        elif self.live_namespace is not None:
            raise ValueError("Live namespace without an explicit Live provider")
        for family in ("speech", "web", "mobile_live", "discord_live", "spend", "pcm_activity"):
            factory = getattr(self, family)
            if factory is not None and not callable(factory):
                raise ValueError(f"invalid explicit provider factory: {family}")


    def isolate_live_state(self, settings: Settings) -> Settings:
        """Keep remote IDs and spend journals out of another provider's state."""
        if self.live_namespace is None:
            return settings
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", self.live_namespace):
            raise ValueError("invalid Live namespace")
        def isolated(raw):
            if not raw:
                return raw
            path = Path(raw)
            target = path.parent / ("jade-provider-" + self.live_namespace) / path.name
            if target.parent.is_symlink() or target.is_symlink():
                raise ValueError("Live provider state cannot use a symlink")
            return str(target)
        return replace(settings, live=replace(settings.live,
            usage_db_path=isolated(settings.live.usage_db_path),
            session_db_path=isolated(settings.live.session_db_path)))

    @staticmethod
    def validate_spend_path(settings: Settings, path) -> None:
        if not path or not Path(path).is_absolute() or Path(path).is_symlink():
            raise ValueError("explicit spend adapter requires a private database path")
        root = Path(settings.live.usage_db_path).parent.resolve()
        if not Path(path).resolve().is_relative_to(root):
            raise ValueError("explicit spend database must stay in the Live namespace")


class ProviderScope:
    """Register each explicitly constructed adapter once, including on failure."""

    def __init__(self, exit_stack):
        self._exit_stack = exit_stack
        self._owned = []

    async def _close(self, close):
        result = close()
        if inspect.isawaitable(result):
            await result

    def make(self, family, factory, settings, methods):
        if not callable(factory):
            raise ValueError(f"no explicit provider for {family}")
        adapter = factory(settings)
        if adapter is None:
            raise ValueError(f"explicit provider unavailable: {family}")
        if not any(adapter is item for item in self._owned):
            self._owned.append(adapter)
            close = getattr(adapter, "close", None)
            if callable(close):
                self._exit_stack.push_async_callback(self._close, close)
        if not all(callable(getattr(adapter, method, None)) for method in methods):
            raise ValueError(f"explicit provider missing required capabilities: {family}")
        return adapter
