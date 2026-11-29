"""Pure routing decisions; transports retain actual session authorization."""
from dataclasses import dataclass, field

from .messages import Incoming, Reply


@dataclass(frozen=True)
class OutputPlan:
    source: Incoming = field(repr=False)
    destinations: tuple[str, ...]
    console_echo: bool = False
    avatar_intent: bool = False
    vts_speaking: bool = False
    voice_document: bool = False
    twitch_oral_required: bool = False

    def includes(self, destination: str) -> bool:
        return destination in self.destinations


class OutputRouter:
    @staticmethod
    def plan(reply: Reply, *, has_speech=False, audio_output="none",
             discord_voice=False, twitch_text=False, twitch_voice=False,
             discord_text=False, local_http=False, mobile=False, avatar=False,
             vts=False, stream_active=False) -> OutputPlan:
        source = reply.source
        platform = source.platform
        destinations = []
        # Never turn an unavailable remote private destination into console output.
        console_echo = platform in ("console", "microphone", "twitch", "discord_voice") or (
            platform == "discord" and not source.private_channel)
        if platform == "twitch":
            if twitch_voice:
                if has_speech and audio_output == "ffplay":
                    destinations.append("local_audio")
            elif twitch_text:
                destinations.append("twitch_text")
        elif platform == "discord":
            if discord_text:
                destinations.append("discord_text")
        elif platform == "local_http":
            if local_http:
                destinations.append("local_http_text")
        elif platform == "mobile":
            if mobile:
                destinations.append("mobile_text")
                if source.requested_speech:
                    destinations.append("mobile_audio")
        elif platform == "discord_voice":
            if has_speech and discord_voice:
                destinations.append("discord_voice")
        elif platform in ("microphone", "console"):
            if has_speech and audio_output == "ffplay":
                destinations.append("local_audio")
        if not destinations and console_echo:
            destinations.append("console_text")
        speaking = (platform in ("console", "microphone", "discord_voice")
                    and any(target in ("local_audio", "discord_voice") for target in destinations))
        return OutputPlan(source, tuple(destinations), console_echo,
                          bool(avatar and not source.private_channel and (
                              stream_active if platform in ("discord", "discord_voice") else console_echo)),
                          bool(vts and speaking and (platform != "discord_voice" or stream_active)),
                          bool(platform == "discord_voice" and discord_voice
                               and discord_text and reply.attachments),
                          bool(platform == "twitch" and twitch_voice))

    @staticmethod
    def public_subtitles(source: Incoming) -> bool:
        return source.platform == "twitch" and not source.private_channel

    @staticmethod
    def can_start_early(source: Incoming, *, has_speech, discord_voice) -> bool:
        # Native adapter revalidates the actual session and speaker.
        return bool(source.platform == "discord_voice" and has_speech and discord_voice)
