"""Canonical in-process interaction envelope, schema v1.

Only the trusted runtime constructs these objects after connector admission.
Source metadata describes provenance, not permission to deliver or execute.
Keep the immutable Incoming payload by reference; no additional durable store.
"""
from dataclasses import dataclass, field
from typing import ClassVar, Literal

from .memory_time import known_timestamp
from .messages import Incoming, Reply

ConversationKey = tuple[str, str]
AudienceHint = Literal["private_origin", "public_chat", "discord_room", "unknown", "internal"]


def classic_lane(platform: str, channel: str) -> ConversationKey:
    """Current classic reservation policy; distinct from dialogue history."""
    return ("discord-room" if platform in ("discord", "discord_voice") else platform, channel)


@dataclass(frozen=True)
class InteractionEvent:
    schema_version: ClassVar[int] = 1
    sequence: int
    payload: Incoming = field(repr=False)
    kind: Literal["message", "operation"] = "message"

    def __post_init__(self):
        if (type(self.sequence) is not int or self.sequence < 0
                or not isinstance(self.payload, Incoming)
                or self.kind not in ("message", "operation")):
            raise ValueError("invalid interaction envelope")

    @property
    def origin_key(self) -> ConversationKey:
        return (self.payload.platform, self.payload.channel)

    @property
    def transport_session(self) -> ConversationKey:
        return self.payload.session

    @property
    def conversation_key(self) -> ConversationKey:
        return self.payload.history_key

    @property
    def admission_lane(self) -> ConversationKey:
        return classic_lane(*self.origin_key)

    @property
    def observed_at(self) -> str | None:
        return known_timestamp(self.payload.observed_at)

    @property
    def modality(self) -> Literal["text", "voice"]:
        return ("voice" if self.payload.platform in ("microphone", "discord_voice")
                else self.payload.input_modality)

    @property
    def audience_hint(self) -> AudienceHint:
        # A hint must never grant a permission, even for a public origin.
        if self.kind == "operation":
            return "internal"
        source = self.payload
        if source.private_channel or source.platform in ("mobile", "local_http", "microphone", "console"):
            return "private_origin"
        if source.platform == "twitch":
            return "public_chat"
        if source.platform in ("discord", "discord_voice"):
            return "discord_room"
        return "unknown"


@dataclass(frozen=True)
class ReplyEvent:
    """A correlated, planned reply; a destination is not proof of delivery.

    The current delivery policy still computes destinations. This contract does
    not grant permissions or infer them from the incoming audience hint.
    """
    schema_version: ClassVar[int] = 1
    interaction: InteractionEvent = field(repr=False)
    payload: Reply = field(repr=False)
    destinations: tuple[str, ...]

    def __post_init__(self):
        if (not isinstance(self.interaction, InteractionEvent)
                or self.interaction.kind != "message"
                or not isinstance(self.payload, Reply)
                or not isinstance(self.destinations, tuple)
                or any(not isinstance(target, str) or not target.strip()
                       for target in self.destinations)):
            raise ValueError("invalid reply envelope")

    @property
    def sequence(self) -> int:
        return self.interaction.sequence

    @property
    def observed_at(self) -> str | None:
        return known_timestamp(self.payload.observed_at)

    @property
    def status(self) -> Literal["planned_not_confirmed"]:
        return "planned_not_confirmed"
