"""Explicit, ephemeral association of a Twitch chat and one Discord call.

Only trusted composition may bind a validated transport. No authorization is
inferred from a nickname, an LLM request, or a connector being enabled.
"""
from dataclasses import dataclass, field
import re
import secrets
from typing import Callable


class StreamUnavailable(RuntimeError):
    """The explicitly associated audience cannot currently accept this turn."""


@dataclass(frozen=True)
class StreamBinding:
    identifier: str
    twitch_channel: str
    discord_channel: str
    voice_session: str
    owner_speaker: int
    transport: object = field(repr=False)
    transport_valid: Callable[[], bool] = field(repr=False, compare=False)
    voice_pending: Callable[[], bool] = field(repr=False, compare=False)

    @property
    def lane(self):
        return ("stream", self.identifier)

    def matches(self, platform, channel):
        if platform == "twitch":
            return channel.casefold() == self.twitch_channel
        return platform in ("discord", "discord_voice") and channel == self.discord_channel

    def accepts(self, source):
        if not self.matches(source.platform, source.channel):
            return False
        if source.private_channel or source.system_initiative:
            return False
        if source.platform == "discord_voice":
            return (source.speaker_id == self.owner_speaker
                    and source.voice_session_id == self.voice_session)
        if source.platform == "discord":
            return source.account_id == str(self.owner_speaker)
        return True


class StreamSessions:
    def __init__(self):
        # Published immutable reference; connector threads only read matches.
        self._binding = None
        self._invalid_binding = None

    @property
    def binding(self):
        return self._binding

    def activate(self, *, twitch_channel, discord_channel, voice_session,
                 owner_speaker, transport, transport_valid, voice_pending):
        if self._binding is not None:
            raise StreamUnavailable("disable the previous stream first")
        if (not isinstance(twitch_channel, str)
                or not re.fullmatch(r"[a-z0-9_]{1,25}", twitch_channel.casefold())
                or not isinstance(discord_channel, str)
                or not re.fullmatch(r"[1-9][0-9]{0,24}", discord_channel)
                or not isinstance(voice_session, str)
                or not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", voice_session)
                or type(owner_speaker) is not int or owner_speaker <= 0
                or transport is None or not callable(transport_valid) or not callable(voice_pending)):
            raise ValueError("invalid trusted Stream association")
        binding = StreamBinding("stream-" + secrets.token_hex(16),
                                twitch_channel.casefold(), discord_channel, voice_session,
                                owner_speaker, transport, transport_valid, voice_pending)
        try:
            available = binding.transport_valid() and not binding.voice_pending()
        except Exception:
            available = False
        if not available:
            raise StreamUnavailable("stream voice destination unavailable or busy")
        self._invalid_binding = None
        self._binding = binding
        return binding

    def disable(self):
        previous, self._binding = self._binding, None
        self._invalid_binding = None
        return previous

    def invalidate(self, binding):
        if binding is not None and binding is self._binding:
            self._invalid_binding = binding

    def suspended(self, binding):
        # Read-only snapshot for capture threads; no SQLite or network here.
        return binding is None or binding is not self._binding or binding is self._invalid_binding

    def valid(self, binding):
        if self.suspended(binding):
            return False
        try:
            available = bool(binding.transport_valid())
        except Exception:
            available = False
        if not available:
            self.invalidate(binding)
        return available

    def match(self, platform, channel):
        binding = self._binding
        return binding if binding is not None and binding.matches(platform, channel) else None

    def admit(self, source):
        binding = self.match(source.platform, source.channel)
        if binding is None:
            return None
        if not binding.accepts(source) or not self.valid(binding):
            raise StreamUnavailable("stream association unavailable")
        # Prefer an already observed Discord utterance/STT over new chat.
        # Once a turn is reserved it remains half-duplex; never preempt it.
        if source.platform != "discord_voice":
            try:
                pending = binding.voice_pending()
            except Exception:
                pending = True
            if pending:
                raise StreamUnavailable("stream voice input already pending")
        return binding
