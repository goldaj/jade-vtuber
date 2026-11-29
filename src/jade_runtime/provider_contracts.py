"""Minimal provider-neutral dialogue contract, with explicit optional capabilities."""
from dataclasses import dataclass
from inspect import getattr_static, iscoroutine
from typing import AsyncIterator, Callable, ContextManager, Protocol
from sqlite3 import Connection
from .messages import Reply
from pathlib import Path


class VisionBackend(Protocol):
    local_only: bool
    async def describe_png(self, png: bytes, question: str) -> str: ...


class ChatBackend(Protocol):
    async def complete(self, messages: list[dict[str, str]]) -> str: ...


@dataclass(frozen=True)
class ChatCapabilities:
    streaming: bool
    tools: bool
    streaming_tools: bool


def describe_chat(backend) -> ChatCapabilities:
    """Discover the existing optional protocol methods without network access.

    Tool support intentionally checks the type: a dynamic mock or untrusted
    provider attribute is not sufficient to authorize a tool call.
    """
    declaration = declared_contract(backend)
    if declaration is not None:
        caps = negotiate_contract("chat", backend).capabilities
        return ChatCapabilities("streaming" in caps, "tools" in caps, "streaming_tools" in caps)
    return ChatCapabilities(
        streaming=callable(getattr(backend, "complete_stream", None)),
        tools=callable(getattr(type(backend), "complete_with_tools", None)),
        streaming_tools=callable(getattr(type(backend), "complete_stream_with_tools", None)),
    )


class SpeechResult(Protocol):
    @property
    def audio(self) -> bytes: ...
    @property
    def transcript(self) -> str: ...


def checked_speech_result(result: SpeechResult) -> tuple[bytes, str]:
    """Reject malformed normalized TTS output before playback or delivery proof."""
    audio = getattr(result, "audio", None)
    transcript = getattr(result, "transcript", None)
    if not isinstance(audio, bytes) or not audio or not isinstance(transcript, str):
        raise ValueError("invalid speech synthesis result")
    return audio, transcript


class TranscriptionBackend(Protocol):
    async def transcribe_wav(self, audio: bytes) -> str: ...


class SynthesisBackend(Protocol):
    async def synthesize_speech(self, text: str, *, intent: str = "neutral") -> SpeechResult: ...


class SpeechBackend(TranscriptionBackend, SynthesisBackend, Protocol):
    """Compatibility facade for callers using both STT and TTS."""


class StreamingSpeechBackend(SynthesisBackend, Protocol):
    supports_streaming: bool
    def stream_speech_pcm(self, text: str, *, intent: str = "neutral") -> AsyncIterator[bytes] | None: ...


def explicit_pcm_factory(backend):
    """Negotiate an optional capability without starting a provider request.

    Explicit substitutions must opt in with a genuine bool and a callable
    method. A method stub alone is not consent to use PCM.
    """
    declaration = declared_contract(backend)
    if declaration is not None:
        if declaration.family not in ("speech", "tts"):
            raise ValueError("invalid PCM contract family")
        if "pcm" not in negotiate_contract(declaration.family, backend).capabilities:
            return None
    if getattr(backend, "supports_streaming", False) is not True:
        return None
    factory = getattr(backend, "stream_speech_pcm", None)
    if not callable(factory):
        return None

    def start(*args, **kwargs):
        # A selected explicit adapter must return its declared iterator.
        # Returning None after invocation is a failure, not consent to retry
        # synthesis as WAV (the first request may already have incurred cost).
        source = factory(*args, **kwargs)
        if (not callable(getattr(source, "__aiter__", None))
                or not callable(getattr(source, "__anext__", None))):
            if iscoroutine(source):
                source.close()
            raise ValueError("invalid explicit PCM iterator")
        return source

    return start


class DiscordLiveChannel(Protocol):
    session_id: str
    async def send_audio(self, pcm: bytes) -> None: ...
    async def send(self, event: dict) -> None: ...
    def __aiter__(self) -> AsyncIterator[dict]: ...
    async def close(self) -> dict: ...


class DiscordLiveBackend(Protocol):
    async def open(self, session_config: dict) -> DiscordLiveChannel: ...
    async def reconcile_close(self, session_id: str): ...


class SpendBackend(Protocol):
    db_path: str | Path
    async def collect(self) -> dict: ...


class PCMActivityBackend(Protocol):
    """Synchronous bounded local energy/activity check; no capture or I/O."""
    def rms(self, data: memoryview) -> float: ...
    def voiced(self, data: bytes, threshold: float) -> bool: ...


# The domain and SQL-transaction contracts are intentionally separate. The
# latter preserves the authoritative SQLite schema and atomic authority checks.
MemoryKey = tuple[str, str]


class RecallBackend(Protocol):
    def search_global(self, *, query: str = "", level: str = "all", kind: str = "all",
                      cursor: int = 0, limit: int = 10,
                      include_source_message_id: bool = False) -> dict: ...
    def recent_topic_fragments(self, key: MemoryKey, scope: str, *, cross_scope: bool = False) -> list[str]: ...
    def relationship_anchors(self, key: MemoryKey, *, limit: int = 2) -> list[dict]: ...
    def retained_memory_ids(self, ids: list[str]) -> set[str]: ...


class IdentityTransactions(Protocol):
    def transaction(self) -> ContextManager[Connection]: ...


class MemoryRepository(RecallBackend, IdentityTransactions, Protocol):
    """Trusted local repository. No model/provider may supply this adapter.

    Transactions retain the existing SQLite schema, foreign keys, rollback and
    identity/consent checks. A different SQL dialect or remote store is NOT a
    drop-in replacement for this version.
    """
    path: Path
    def account(self, key: MemoryKey) -> str | None: ...
    def is_goldaj(self, key: MemoryKey) -> bool: ...
    def enable(self, key: MemoryKey) -> str: ...
    def auto_enable(self, key: MemoryKey) -> bool: ...
    def put(self, key: MemoryKey, *, kind: str, scope: str, summary: str, **kwargs) -> bool: ...
    def put_requested_ordinary(self, key: MemoryKey, *, scope: str, summary: str, **kwargs) -> str: ...
    def put_self_core(self, key: MemoryKey, *, summary: str, **kwargs) -> bool: ...
    def recall_self_core(self, key: MemoryKey, *, limit: int = 6) -> list[dict]: ...
    def delete_self_core(self, key: MemoryKey, memory_id: str) -> bool: ...
    def revision(self) -> int: ...
    def recall_candidates(self, key: MemoryKey, scope: str, **kwargs) -> list[dict]: ...
    def recall(self, key: MemoryKey, scope: str, *, limit: int = 8) -> list[dict]: ...
    def recall_linked(self, key: MemoryKey, scope: str, **kwargs) -> list[dict]: ...
    def list_for_account(self, key: MemoryKey) -> list[dict]: ...
    def delete_memory(self, key: MemoryKey, memory_id: str) -> bool: ...
    def prune_expired(self) -> tuple[int, int]: ...
    def append_conversation_turn(self, key: MemoryKey, scope: str, **kwargs) -> bool: ...
    def recent_conversation_turns(self, key: MemoryKey, scope: str, **kwargs) -> list[dict]: ...
    def begin_link(self, key: MemoryKey, **kwargs) -> str: ...
    def complete_link(self, target: MemoryKey, token: str) -> bool: ...
    def unlink(self, key: MemoryKey) -> bool: ...


MEMORY_METHODS = (
    "transaction", "search_global", "recent_topic_fragments", "relationship_anchors",
    "retained_memory_ids", "account", "is_goldaj", "enable", "auto_enable",
    "put", "put_requested_ordinary", "put_self_core", "recall_self_core",
    "delete_self_core", "revision", "recall_candidates", "recall", "recall_linked",
    "list_for_account", "delete_memory", "prune_expired", "append_conversation_turn",
    "recent_conversation_turns", "begin_link", "complete_link", "unlink",
)


class RendererBackend(Protocol):
    async def start(self) -> "RendererBackend": ...
    async def close(self) -> None: ...
    def set_intent(self, label: str) -> None: ...
    def observer(self, source: str) -> Callable[[str, bytes], None]: ...


class HotkeyBackend(Protocol):
    async def __aenter__(self) -> "HotkeyBackend": ...
    async def __aexit__(self, exc_type, exc, tb): ...
    async def trigger_hotkey(self, hotkey: str) -> bool: ...


class GatewayBackend(Protocol):
    def deliver(self, reply: Reply) -> None: ...
    async def serve_forever(self) -> None: ...


class DiscordTextBackend(Protocol):
    async def connect_forever(self) -> None: ...
    async def send_chat(self, channel: str, text: str, **kwargs) -> bool: ...


class TwitchTextBackend(Protocol):
    async def connect_forever(self) -> None: ...
    async def send_chat(self, text: str) -> bool: ...


class MicrophoneBackend(Protocol):
    async def loop(self, duration: float = 3.0) -> None: ...


# Versioned contract catalogue for the trusted composition root. The optional
# declaration is a local adapter assertion, not a model tool, permission, or
# proof that a remote service is reachable. Legacy adapters are still supported
# at v1 and are explicitly marked shape_only instead of claiming negotiation.
@dataclass(frozen=True)
class AdapterDeclaration:
    family: str
    version: int = 1
    capabilities: frozenset[str] = frozenset()


@dataclass(frozen=True)
class AdapterSpec:
    required: tuple[str, ...]
    optional: tuple[tuple[str, str], ...] = ()
    version: int = 1


ADAPTER_SPECS = {
    "chat": AdapterSpec(("complete",), (("streaming", "complete_stream"),
        ("tools", "complete_with_tools"), ("streaming_tools", "complete_stream_with_tools"))),
    "speech": AdapterSpec(("transcribe_wav", "synthesize_speech"), (("pcm", "stream_speech_pcm"),)),
    "stt": AdapterSpec(("transcribe_wav",)),
    "tts": AdapterSpec(("synthesize_speech",), (("pcm", "stream_speech_pcm"),)),
    "web": AdapterSpec(("search",)),
    "mobile_live": AdapterSpec(("create_session", "attach")),
    "discord_live": AdapterSpec(("open", "reconcile_close")),
    "spend": AdapterSpec(("collect",)),
    "pcm_activity": AdapterSpec(("rms", "voiced")),
    "memory": AdapterSpec(MEMORY_METHODS, (("structured_recall", "search_structured_global"),)),
    "renderer": AdapterSpec(("start", "close", "set_intent", "observer")),
    "hotkeys": AdapterSpec(("__aenter__", "__aexit__", "trigger_hotkey")),
    "local_http": AdapterSpec(("deliver", "serve_forever")),
    "mobile": AdapterSpec(("deliver", "serve_forever")),
    "discord": AdapterSpec(("connect_forever", "send_chat")),
    "twitch": AdapterSpec(("connect_forever", "send_chat")),
    "microphone": AdapterSpec(("loop",)),
    # Dormant families are documented only; negotiation never activates them.
    "vision": AdapterSpec(("describe_png",)),
    "mission_local": AdapterSpec(("propose_plan", "reason")),
}


@dataclass(frozen=True)
class NegotiatedContract:
    family: str
    version: int
    mode: str
    capabilities: frozenset[str]

    def public(self):
        return {"family": self.family, "version": self.version, "mode": self.mode,
                "capabilities": sorted(self.capabilities)}


def declared_contract(backend):
    # No dynamic __getattr__/Mock inference or property execution.
    value = getattr_static(backend, "jade_contract", None)
    if value is not None and type(value) is not AdapterDeclaration:
        raise ValueError("invalid adapter contract declaration")
    return value


def _optional_supported(family, backend, capability, method):
    if capability == "pcm":
        return (getattr(backend, "supports_streaming", False) is True
                and callable(getattr(backend, method, None)))
    if family in ("chat", "memory") and capability in ("tools", "streaming_tools", "structured_recall"):
        return callable(getattr(type(backend), method, None))
    return callable(getattr(backend, method, None))


def negotiate_contract(family, backend):
    spec = ADAPTER_SPECS.get(family)
    if spec is None:
        raise ValueError("unknown adapter contract family")
    if not all(callable(getattr(backend, method, None)) for method in spec.required):
        raise ValueError(f"explicit provider missing required capabilities: {family}")
    declaration = declared_contract(backend)
    available = frozenset(name for name, method in spec.optional
                          if _optional_supported(family, backend, name, method))
    if declaration is None:
        return NegotiatedContract(family, spec.version, "shape_only", available)
    if (declaration.family != family or type(declaration.version) is not int
            or declaration.version != spec.version or type(declaration.capabilities) is not frozenset
            or not declaration.capabilities <= available):
        raise ValueError(f"incompatible declared adapter contract: {family}")
    if ("streaming_tools" in declaration.capabilities
            and not {"streaming", "tools"} <= declaration.capabilities):
        raise ValueError("streaming tools require streaming and tools")
    return NegotiatedContract(family, spec.version, "declared_v1", declaration.capabilities)
