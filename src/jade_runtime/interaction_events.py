"""Canonical in-process interaction envelope, schema v1.

Only the trusted runtime constructs these objects after connector admission.
Source metadata describes provenance, not permission to deliver or execute.
Keep the immutable Incoming payload by reference; no additional durable store.
"""
from dataclasses import dataclass, field
import re
import struct
from typing import ClassVar, Literal

from .memory_time import known_timestamp
from .messages import Incoming, Reply

ConversationKey = tuple[str, str]
AudienceHint = Literal["private_origin", "public_chat", "discord_room", "unknown", "internal"]


def classic_lane(platform: str, channel: str) -> ConversationKey:
    """Current classic reservation policy; distinct from dialogue history."""
    return ("discord-room" if platform in ("discord", "discord_voice") else platform, channel)


@dataclass(frozen=True)
class PrivateImagePayload:
    """Reference to a sanitized PNG from the trusted private intake.

    No second image copy, filename, digest or log representation. The gateway
    is responsible for full validation before constructing this payload.
    """
    schema_version: ClassVar[int] = 1
    png: bytes = field(repr=False)

    def __post_init__(self):
        if (type(self.png) is not bytes or not 33 <= len(self.png) <= 1000000
                or self.png[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"):
            raise ValueError("invalid private image reference")
        w, h = self.dimensions
        if not 1 <= w <= 4096 or not 1 <= h <= 4096 or w * h > 4000000:
            raise ValueError("invalid private image dimensions")

    @property
    def dimensions(self):
        return struct.unpack_from(">II", self.png, 16)


@dataclass(frozen=True)
class InteractionEvent:
    schema_version: ClassVar[int] = 1
    sequence: int
    payload: Incoming = field(repr=False)
    kind: Literal["message", "operation"] = "message"
    media: PrivateImagePayload | None = field(default=None, repr=False)

    def __post_init__(self):
        if (type(self.sequence) is not int or self.sequence < 0
                or not isinstance(self.payload, Incoming)
                or self.kind not in ("message", "operation")
                or (self.media is not None and (not isinstance(self.media, PrivateImagePayload)
                    or self.kind != "operation" or self.payload.platform != "mobile"))):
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
        if self.payload.stream_session_id:
            return ("stream", self.payload.stream_session_id)
        return classic_lane(*self.origin_key)

    @property
    def observed_at(self) -> str | None:
        return known_timestamp(self.payload.observed_at)

    @property
    def modality(self) -> Literal["text", "voice", "image"]:
        if self.media is not None:
            return "image"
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


def validate_reply_origin(interaction, reply):
    """Reject a mismatched reply before planning, acknowledgement or delivery."""
    if (not isinstance(interaction, InteractionEvent) or interaction.kind != "message"
            or not isinstance(reply, Reply) or not isinstance(reply.source, Incoming)
            or reply.source != interaction.payload
            or reply.source.observed_at != interaction.payload.observed_at
            or (reply.diagnostic_sequence is not None
                and reply.diagnostic_sequence != interaction.sequence)):
        raise ValueError("reply origin or sequence mismatch")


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
        validate_reply_origin(self.interaction, self.payload)
        if (not isinstance(self.destinations, tuple)
                or len(self.destinations) > 16
                or any(not isinstance(target, str) or not target.strip() or len(target) > 64
                       for target in self.destinations)
                or len(set(self.destinations)) != len(self.destinations)):
            raise ValueError("invalid reply destinations")

    @property
    def sequence(self) -> int:
        return self.interaction.sequence

    @property
    def observed_at(self) -> str | None:
        return known_timestamp(self.payload.observed_at)

    @property
    def status(self) -> Literal["planned_not_confirmed"]:
        return "planned_not_confirmed"


# Observations are intentionally a smaller contract than delivery plans.
# Handoff, human audition and a provider-side generation are not receipts.
_DELIVERY_PROOFS = {
    ("transport_accepted", "discord_text"): "discord_api",
    ("playback_completed", "discord_voice"): "discord_audio_consumer",
    ("playback_completed", "local_audio"): "ffplay_exit_zero",
    ("server_write_completed", "mobile_text"): "mobile_writer_drained",
    ("server_write_completed", "mobile_audio"): "mobile_writer_drained",
    ("client_received", "mobile_text"): "pwa_reply_received",
    ("playback_completed", "mobile_audio"): "web_audio_ended",
    ("server_write_completed", "local_http_text"): "http_writer_drained",
}


@dataclass(frozen=True)
class DeliveryEvidence:
    schema_version: ClassVar[int] = 1
    sequence: int
    stage: str
    destination: str
    proof: str

    def __post_init__(self):
        if (type(self.sequence) is not int or self.sequence < 0
                or not all(isinstance(value, str) for value in (self.stage, self.destination, self.proof))
                or _DELIVERY_PROOFS.get((self.stage, self.destination)) != self.proof):
            raise ValueError("unrecognized delivery evidence")

    def diagnostic_fields(self):
        # Keep the existing logging interface and disclose no private payload.
        return {"turn": self.sequence, "destination": self.destination,
                "delivery_stage": self.stage, "evidence": self.proof}


@dataclass(frozen=True)
class OperationResultEvent:
    schema_version: ClassVar[int] = 1
    interaction: InteractionEvent = field(repr=False)
    payload: object = field(repr=False)

    def __post_init__(self):
        if not isinstance(self.interaction, InteractionEvent) or self.interaction.kind != "operation":
            raise ValueError("operation correlation required")

    @property
    def sequence(self):
        return self.interaction.sequence


LIVE_TRANSCRIPT_ROLES = {
    "session.input_transcript.delta": "user",
    "session.output_transcript.delta": "assistant",
}
_LIVE_DELEGATION = "session.delegation.created"
_LIVE_ID = re.compile(r"[A-Za-z0-9_.:-]{1,256}\Z")


@dataclass(frozen=True)
class NativeLiveEvent:
    """Validated existing Live adapter event, not an instruction or receipt.

    Its original provider payload is retained by reference for the existing
    idempotency fingerprint. The bridge owns session identity, permission and
    observation time. No change of provider protocol or journal format.
    """
    schema_version: ClassVar[int] = 1
    payload: dict = field(repr=False)

    def __post_init__(self):
        event = self.payload
        if not isinstance(event, dict):
            raise ValueError("invalid Live event")
        kind = event.get("type")
        eid = event.get("event_id")
        if not isinstance(kind, str):
            raise ValueError("invalid Live event type")
        if not isinstance(eid, str) or not 1 <= len(eid) <= 256:
            raise ValueError("Live provider event_id required")
        if kind in LIVE_TRANSCRIPT_ROLES:
            if (not isinstance(event.get("delta"), str) or len(event["delta"]) > 16000
                    or type(event.get("start_ms")) is not int
                    or type(event.get("end_ms")) is not int
                    or not 0 <= event["start_ms"] <= event["end_ms"] <= 86400000):
                raise ValueError("invalid Live transcript interval")
        elif kind == _LIVE_DELEGATION:
            delegation = event.get("delegation")
            if (not isinstance(delegation, dict) or delegation.get("target") != "client"
                    or not isinstance(delegation.get("id"), str)
                    or not _LIVE_ID.fullmatch(delegation["id"])
                    or type(event.get("offset_ms")) is not int
                    or not 0 <= event["offset_ms"] <= 86400000):
                raise ValueError("invalid Live delegation")
        else:
            raise ValueError("unsupported Live event")

    @classmethod
    def from_provider(cls, event):
        if not isinstance(event, dict):
            raise ValueError("invalid Live event")
        if not isinstance(event.get("type"), str):
            raise ValueError("invalid Live event type")
        if event.get("type") not in (*LIVE_TRANSCRIPT_ROLES, _LIVE_DELEGATION):
            return None
        return cls(event)

    @property
    def event_id(self):
        return self.payload["event_id"]

    @property
    def kind(self):
        return self.payload["type"]

    @property
    def role(self):
        return LIVE_TRANSCRIPT_ROLES.get(self.kind, "")

    def transcript_chunk(self, *, sequence, observed_at):
        if not self.role:
            raise ValueError("transcript required")
        return {"event_id": self.event_id, "role": self.role,
                "delta": self.payload["delta"], "start_ms": self.payload["start_ms"],
                "end_ms": self.payload["end_ms"], "seq": sequence,
                "created_at": observed_at}
