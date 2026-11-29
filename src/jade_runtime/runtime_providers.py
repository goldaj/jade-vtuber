"""Explicit composition seam for isolated provider substitutions.

The normal CLI still selects the original adapters. Explicit factories are a
programmatic integration/test interface, never a fallback or a model switch.
Factories must be constructed with isolated data when used with test doubles.
"""
from __future__ import annotations

from dataclasses import dataclass
import inspect
from typing import Callable, TYPE_CHECKING

from .provider_contracts import ChatBackend, SpeechBackend, DiscordLiveBackend, SpendBackend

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

    def validate(self, *, speech_required: bool, web_required: bool) -> None:
        if not callable(self.chat):
            raise ValueError("explicit chat factory required")
        if speech_required and not callable(self.speech):
            raise ValueError("explicit speech factory required for active voice routes")
        if web_required and not callable(self.web):
            raise ValueError("explicit web factory required for enabled search")
        if (self.discord_live is None) != (self.spend is None):
            raise ValueError("Discord Live requires an explicit matching spend collector")
        for family in ("speech", "web", "mobile_live", "discord_live", "spend"):
            factory = getattr(self, family)
            if factory is not None and not callable(factory):
                raise ValueError(f"invalid explicit provider factory: {family}")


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
