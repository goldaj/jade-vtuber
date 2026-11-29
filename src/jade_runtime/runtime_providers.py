"""Explicit composition seam for isolated provider substitutions.

The normal CLI still selects the original adapters. Explicit factories are a
programmatic integration/test interface, never a fallback or a model switch.
Factories must be constructed with isolated data when used with test doubles.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import inspect
from pathlib import Path
import re
from typing import Callable, TYPE_CHECKING

from .provider_contracts import (ChatBackend, SpeechBackend, TranscriptionBackend, SynthesisBackend, DiscordLiveBackend,
                                 SpendBackend, PCMActivityBackend, MemoryRepository,
                                 RendererBackend, HotkeyBackend, GatewayBackend,
                                 DiscordTextBackend, TwitchTextBackend, MicrophoneBackend, VisionBackend, checked_speech_result, explicit_pcm_factory,
                                 ADAPTER_SPECS, negotiate_contract)

if TYPE_CHECKING:
    from .config import Settings
    from .live_provider import LiveProvider
    from .web_search import SearchProvider
    from .mission_planning import LocalMissionBackend


@dataclass(frozen=True)
class RuntimeComponents:
    """Trusted local integration seams, not model tools or public configuration.

    Omitted factories preserve the normal production connector. A supplied
    factory must preserve the transport's authorization and routing contract;
    it is never retried with another connector after failure.
    """
    memory: Callable[[Path], MemoryRepository] | None = None
    renderer: Callable[..., RendererBackend] | None = None
    hotkeys: Callable[..., HotkeyBackend] | None = None
    local_http: Callable[..., GatewayBackend] | None = None
    mobile: Callable[..., GatewayBackend] | None = None
    discord: Callable[..., DiscordTextBackend] | None = None
    twitch: Callable[..., TwitchTextBackend] | None = None
    microphone: Callable[..., MicrophoneBackend] | None = None

    def validate(self) -> None:
        for name in ("memory", "renderer", "hotkeys", "local_http", "mobile",
                     "discord", "twitch", "microphone"):
            value = getattr(self, name)
            if value is not None and not callable(value):
                raise ValueError(f"invalid explicit component factory: {name}")

    @staticmethod
    def validate_memory_path(store, path: Path) -> None:
        raw = getattr(store, "path", None)
        if not isinstance(raw, (str, Path)):
            raise ValueError("memory adapter must use the configured private SQLite path")
        selected = Path(raw)
        if (not selected.is_absolute() or selected.is_symlink() or path.is_symlink()
                or selected.resolve() != path.resolve()):
            raise ValueError("memory adapter must use the configured private SQLite path")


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
    components: RuntimeComponents = field(default_factory=RuntimeComponents)
    stt: Callable[[Settings], TranscriptionBackend] | None = None
    tts: Callable[[Settings], SynthesisBackend] | None = None
    vision: Callable[[Settings], VisionBackend] | None = None
    mission_local: Callable[[Settings], LocalMissionBackend] | None = None

    def validate(self, *, speech_required: bool, web_required: bool) -> None:
        if not isinstance(self.components, RuntimeComponents):
            raise ValueError("invalid explicit runtime components")
        self.components.validate()
        if not callable(self.chat):
            raise ValueError("explicit chat factory required")
        separate = self.stt is not None or self.tts is not None
        if separate and (self.speech is not None or not callable(self.stt) or not callable(self.tts)):
            raise ValueError("choose a combined speech factory OR both explicit STT and TTS factories")
        if speech_required and not (callable(self.speech) or separate):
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
        for family in ("speech", "web", "mobile_live", "discord_live", "spend", "pcm_activity", "stt", "tts", "vision", "mission_local"):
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


class SpeechPair:
    """Combine independently selected STT/TTS for existing voice callers.

    This facade owns neither adapter; ProviderScope closes them exactly once.
    No cross-provider retry or second synthesis is introduced.
    """
    def __init__(self, stt: TranscriptionBackend, tts: SynthesisBackend):
        self.stt, self.tts = stt, tts

    @property
    def settings(self):
        return getattr(self.tts, "settings", None)

    @property
    def supports_streaming(self):
        return explicit_pcm_factory(self.tts) is not None

    async def transcribe_wav(self, audio):
        text = await self.stt.transcribe_wav(audio)
        if not isinstance(text, str):
            raise ValueError("invalid transcription result")
        return text

    async def synthesize_speech(self, text, *, intent="neutral"):
        result = await self.tts.synthesize_speech(text, intent=intent)
        checked_speech_result(result)
        return result

    def stream_speech_pcm(self, text, *, intent="neutral"):
        stream = explicit_pcm_factory(self.tts)
        return stream(text, intent=intent) if stream is not None else None

    async def synthesize_wav(self, text):
        return (await self.synthesize_speech(text)).audio


@dataclass
class _AdapterLease:
    adapter: object
    managed: bool
    exclusive: bool
    close: Callable | None
    released: bool = False
    close_state: str = "not_requested"


class ProviderScope:
    """Register each constructed adapter once, including on failure.

    Shared adapters must agree on who owns their shutdown. Optional modules
    with independent release own an exclusive lease, never a shared adapter.
    """

    def __init__(self, exit_stack):
        self._exit_stack = exit_stack
        self._owned: list[_AdapterLease] = []
        self._contract_observations = {}

    async def _close(self, lease):
        if lease.released:
            return
        lease.released = True
        try:
            if lease.close is not None:
                result = lease.close()
                if inspect.isawaitable(result):
                    await result
        except BaseException:
            lease.close_state = "close_failed_or_interrupted"
            raise
        else:
            lease.close_state = "closed" if lease.close is not None else "no_close_hook"

    async def release(self, adapter):
        """Dispose an exclusive optional module without stopping the runtime."""
        lease = next((item for item in self._owned if item.adapter is adapter), None)
        if lease is None or not lease.managed or not lease.exclusive:
            raise ValueError("adapter is not exclusively scope-owned")
        await self._close(lease)

    def speech_for(self, selection: RuntimeProviders, settings: Settings):
        if selection.speech is not None:
            return self.registered("speech", selection.speech, settings)
        stt = self.registered("stt", selection.stt, settings)
        tts = self.registered("tts", selection.tts, settings)
        return SpeechPair(stt, tts)

    def registered(self, family, factory, *args, **kwargs):
        """Use one catalogue for requirements, negotiation and diagnostics."""
        spec = ADAPTER_SPECS.get(family)
        if spec is None or family in self._contract_observations:
            raise ValueError("unknown or duplicate registered adapter family")
        try:
            adapter = self.construct(family, factory, spec.required, *args, **kwargs)
            contract = negotiate_contract(family, adapter)
            lease = next(item for item in self._owned if item.adapter is adapter)
        except (OSError, RuntimeError):
            self._contract_observations[family] = ("unavailable", None, None)
            raise
        except Exception:
            self._contract_observations[family] = ("rejected", None, None)
            raise
        self._contract_observations[family] = ("accepted", contract, lease)
        return adapter

    def contract_report(self):
        """Safe local evidence only. Accepted shape != connection or execution."""
        result = []
        for family, spec in sorted(ADAPTER_SPECS.items()):
            status, contract, lease = self._contract_observations.get(family, ("not_observed", None, None))
            row = {"family": family, "version": spec.version, "status": status}
            if contract is not None:
                row.update(contract.public())
            if lease is not None and lease.released:
                row["lifecycle"] = lease.close_state
            result.append(row)
        return {"source": "local_composition_contracts", "families": result,
                "limits": "contract compatibility only; native paths not registered here may be active"}

    def make(self, family, factory, settings, methods):
        return self.construct(family, factory, methods, settings)

    def construct(self, family, factory, methods, *args, register_close=True,
                  exclusive=False, **kwargs):
        if not callable(factory):
            raise ValueError(f"no explicit provider for {family}")
        if exclusive and not register_close:
            raise ValueError("exclusive adapter must be scope-owned")
        adapter = factory(*args, **kwargs)
        if adapter is None:
            raise ValueError(f"explicit provider unavailable: {family}")
        lease = next((item for item in self._owned if item.adapter is adapter), None)
        if lease is not None:
            if (lease.managed != register_close or lease.exclusive or exclusive
                    or lease.released):
                raise ValueError(f"incompatible adapter lifecycle ownership: {family}")
        else:
            close = getattr(adapter, "close", None)
            lease = _AdapterLease(adapter, register_close, exclusive,
                                  close if callable(close) else None)
            self._owned.append(lease)
            if register_close:
                self._exit_stack.push_async_callback(self._close, lease)
        if not all(callable(getattr(adapter, method, None)) for method in methods):
            raise ValueError(f"explicit provider missing required capabilities: {family}")
        return adapter
