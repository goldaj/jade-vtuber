"""Minimal provider-neutral dialogue contract, with explicit optional capabilities."""
from dataclasses import dataclass
from typing import AsyncIterator, Protocol
from pathlib import Path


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


class SpeechBackend(Protocol):
    async def transcribe_wav(self, audio: bytes) -> str: ...
    async def synthesize_speech(self, text: str, *, intent: str = "neutral") -> SpeechResult: ...


class StreamingSpeechBackend(SpeechBackend, Protocol):
    def stream_speech_pcm(self, text: str, *, intent: str = "neutral") -> AsyncIterator[bytes] | None: ...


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
