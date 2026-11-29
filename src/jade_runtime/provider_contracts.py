"""Minimal provider-neutral dialogue contract, with explicit optional capabilities."""
from dataclasses import dataclass
from typing import Protocol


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
