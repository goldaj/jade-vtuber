"""Owner-only, ephemeral classical Stream control.

This controller is composed only by main and exposed only behind the mobile
owner authentication. It never accepts a channel, speaker, or transport from
a request or an LLM. A suspended association must be explicitly switched off.
"""
import asyncio

from .stream_sessions import StreamUnavailable


class StreamControl:
    def __init__(self, runtime, bridge, *, twitch_client, twitch_channel, is_owner):
        self.runtime, self.bridge = runtime, bridge
        self.twitch_client, self.twitch_channel = twitch_client, twitch_channel
        self.is_owner = is_owner
        self.lock = asyncio.Lock()

    def status(self, reason=None):
        binding = self.runtime.stream_sessions.binding
        enabled = binding is not None
        active = enabled and self.runtime.stream_sessions.valid(binding)
        return {"available": True, "enabled": enabled,
                "state": "active" if active else ("suspended" if enabled else "off"),
                "reason": reason or ("destination_lost" if enabled and not active else "")}

    @staticmethod
    def _twitch_valid(client, writer, channel):
        return (writer is not None and getattr(client, "writer", None) is writer
                and getattr(client, "channel", None) == channel
                and callable(getattr(writer, "is_closing", None)) and not writer.is_closing())

    async def set_enabled(self, enabled):
        if type(enabled) is not bool:
            raise ValueError("invalid Stream setting")
        async with self.lock:
            bridge = self.bridge
            if not enabled:
                if self.runtime.stream_sessions.binding is not None:
                    bridge.set_stream_transition(True)
                    try:
                        await self.runtime.disable_stream()
                        bridge.discard_stream_capture()
                    finally:
                        bridge.set_stream_transition(False)
                return self.status()
            if self.runtime.stream_sessions.binding is not None:
                return self.status()
            bridge.set_stream_transition(True)
            try:
                # Bind to this exact IRC connection and voice generation.
                client = self.twitch_client()
                writer = getattr(client, "writer", None)
                if not self._twitch_valid(client, writer, self.twitch_channel):
                    return self.status("twitch_unavailable")
                context = bridge.delivery_context()
                if context is None:
                    return self.status("discord_unavailable")
                owner = bridge.stream_owner_candidate(context)
                if owner is None or not self.is_owner(owner):
                    return self.status("owner_voice_required")
                if bridge.stream_voice_pending():
                    return self.status("voice_busy")
                if bridge.live is not None:
                    await bridge.live.suspend_for_stream()
                    if not bridge.live.playback_allowed():
                        return self.status("voice_busy")
                def still_valid():
                    return (self._twitch_valid(client, writer, self.twitch_channel)
                            and bridge.stream_owner_candidate(context) == owner
                            and self.is_owner(owner))
                # Runtime also rejects an in-flight turn from either origin.
                self.runtime.activate_stream(
                    twitch_channel=self.twitch_channel, discord_channel=str(context.channel_id),
                    voice_session=context.session_id, owner_speaker=owner, transport=context,
                    transport_valid=still_valid, voice_pending=bridge.stream_voice_pending)
                return self.status()
            except StreamUnavailable:
                return self.status("voice_busy")
            except (OSError, ValueError, RuntimeError):
                return self.status("unavailable")
            finally:
                bridge.set_stream_transition(False)
