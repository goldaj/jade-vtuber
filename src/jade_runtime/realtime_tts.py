"""Shared OpenAI Realtime text-to-speech transport for Jade.

Synthesis requests PCM 24 kHz and verifies the terminal response. The legacy
adapter produces an in-memory WAV; the progressive adapter yields PCM chunks.
The streaming path can reuse one healthy session across successive responses. No audio, text, key or provider error is
logged. Real speech fidelity, latency, account access and cost are unverified.

OpenAI references:
https://developers.openai.com/api/docs/guides/text-to-speech
https://developers.openai.com/api/docs/guides/realtime-conversations
https://developers.openai.com/api/reference/resources/realtime/server-events
"""
from __future__ import annotations

from .intent_engine import INTENTS, voice_direction
from .pcm_timing import active_pcm_timing
from .speech_limits import MAX_TTS_PCM_BYTES, PCM_BYTES_PER_SECOND

import asyncio
import base64
import binascii
from dataclasses import dataclass
from contextlib import asynccontextmanager
from io import BytesIO
import math
import re
import unicodedata
import wave


class RealtimeTTSError(RuntimeError):
    """Sanitized error; never includes transmitted text or provider details."""


class _PreflightTransportFailure(RealtimeTTSError):
    """Connection failed before response.create: safe to reconnect exactly once."""


@dataclass(frozen=True, repr=False)
class SpokenAudio:
    """WAV and provider transcript, both kept in memory by the caller."""

    audio: bytes
    transcript: str


def _field(value, name, default=None):
    if isinstance(value, dict):
        return value.get(name, default)
    return getattr(value, name, default)


def _words(text: str) -> tuple[str, ...]:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    return tuple(re.findall(r"[^\W_]+", normalized, flags=re.UNICODE))


def _wav(pcm: bytes) -> bytes:
    if not pcm or len(pcm) % 2:
        raise RealtimeTTSError("Invalid synthesized audio")
    out = BytesIO()
    with wave.open(out, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(24000)
        stream.writeframes(pcm)
    return out.getvalue()


class RealtimeConnectionPool:
    """Reuse a healthy Realtime WebSocket for successive voice turns.

    Only one synthesis may own the connection at a time. Any failed or cancelled
    turn discards the socket, without retrying a potentially billable response.
    Explicit close is required when shutting down the owning OpenAIServices.
    """

    def __init__(self, client):
        self.client = client
        self._lock = asyncio.Lock()
        self._manager = None
        self._connection = None
        self._signature = None

    @staticmethod
    async def _close_manager(manager):
        try:
            async with asyncio.timeout(2):
                await manager.__aexit__(None, None, None)
        except asyncio.CancelledError:
            raise
        except Exception:
            pass

    async def _discard(self):
        manager, self._manager = self._manager, None
        self._connection = None
        self._signature = None
        if manager is not None:
            await self._close_manager(manager)

    @asynccontextmanager
    async def connect(self, **kwargs):
        async with self._lock:
            if self._connection is not None and kwargs != self._signature:
                await self._discard()
            if self._connection is None:
                manager = self.client.realtime.connect(**kwargs)
                try:
                    connection = await manager.__aenter__()
                except BaseException:
                    await self._close_manager(manager)
                    raise
                self._manager = manager
                self._connection = connection
                self._signature = dict(kwargs)
            try:
                yield self._connection
            except BaseException:
                await self._discard()
                raise

    async def close(self):
        async with self._lock:
            await self._discard()


class RealtimeTTS:
    """Synthesize one response at a time on a caller-owned AsyncOpenAI client.

    `client.realtime.connect()` is injectable to permit tests without a network.
    The default transcript check fails closed on wording changes; formatting,
    spoken numbers, abbreviations and other legitimate variations may therefore
    be rejected. Disabling it removes that safeguard, not the completion checks.
    """

    def __init__(self, client, *, model="gpt-realtime-2.1-mini", voice="coral",
                 timeout_seconds=60.0, max_audio_bytes=MAX_TTS_PCM_BYTES,
                 verify_transcript=True, connection_pool=None, speed=1.0,
                  intent="neutral"):
        if (not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", model)
                or not isinstance(voice, str) or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", voice)
                or isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (float, int))
                or not math.isfinite(timeout_seconds) or not 1 <= timeout_seconds <= 180
                or isinstance(speed, bool) or not isinstance(speed, (float, int))
                or not math.isfinite(speed) or not 0.25 <= speed <= 1.5
                or intent not in INTENTS
                 or type(max_audio_bytes) is not int or not 2 <= max_audio_bytes <= 10_000_000
                or type(verify_transcript) is not bool):
            raise ValueError("invalid realtime synthesis settings")
        self.client = client
        self.model = model
        self.voice = voice
        self.speed = float(speed)
        self.intent = intent
        self.timeout_seconds = float(timeout_seconds)
        self.max_audio_bytes = max_audio_bytes
        self.verify_transcript = verify_transcript
        self.connection_pool = connection_pool

    async def synthesize_wav(self, text: str) -> bytes:
        """Compatibility wrapper when the provider transcript is not needed."""
        return (await self.synthesize(text)).audio

    async def synthesize(self, text: str) -> SpokenAudio:
        return await self._synthesize(text)

    async def stream_pcm(self, text: str):
        """Yield 24 kHz mono signed PCM before response.done, with one billable turn.

        No text, keys or PCM are persisted. The queue bounds transport-to-consumer
        buffering; closing the generator cancels the upstream response. A provider
        error after audio emission propagates without retrying the spoken portion.
        """
        if self.verify_transcript:
            raise ValueError("streaming cannot verify the transcript before playback")
        queue = asyncio.Queue(maxsize=16)  # at most 16 x 9,600-byte fragments
        async def offer(chunk):
            for offset in range(0, len(chunk), 9600):
                await queue.put(chunk[offset:offset + 9600])

        task = asyncio.create_task(self._synthesize(text, on_chunk=offer))
        try:
            while True:
                if task.done() and queue.empty():
                    await task  # terminal provider error is never swallowed
                    return
                try:
                    # queue.get wakes immediately for PCM. The short timeout
                    # only lets us observe a producer that finished with zero
                    # further chunks; it avoids a completed-task busy loop.
                    chunk = await asyncio.wait_for(queue.get(), timeout=0.05)
                except TimeoutError:
                    continue
                yield chunk
        finally:
            if not task.done():
                task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def _synthesize(self, text: str, *, on_chunk=None) -> SpokenAudio:
        if not isinstance(text, str) or not text.strip() or len(text) > 4096:
            raise ValueError("invalid speech text")
        if self.verify_transcript and not _words(text):
            raise ValueError("speech text contains no comparable words")
        try:
            # Progressive consumers may play slower than the provider produces.
            # Do not count bounded output backpressure as a stalled API call.
            # Per-recv timeout below still limits real provider inactivity.
            output_seconds = self.max_audio_bytes / PCM_BYTES_PER_SECOND if on_chunk is not None else 0
            async with asyncio.timeout(self.timeout_seconds + output_seconds + (10 if on_chunk else 0)):
                transport = self.connection_pool if self.connection_pool is not None else self.client.realtime
                attempts = 2 if self.connection_pool is not None else 1
                for attempt in range(attempts):
                    try:
                        async with transport.connect(
                            model=self.model, max_retries=0, max_queue_size=64,
                            websocket_connection_options={"max_size": 1_048_576},
                        ) as connection:
                            return await self._request(connection, text, on_chunk=on_chunk)
                    except _PreflightTransportFailure:
                        if attempt == attempts - 1:
                            raise
                        # No response.create was called. A stale pooled socket
                        # can be replaced without repeating billable speech.
        except asyncio.CancelledError:
            raise
        except TimeoutError:
            raise RealtimeTTSError("Realtime synthesis timed out") from None
        except RealtimeTTSError:
            raise
        except Exception:
            raise RealtimeTTSError("Realtime synthesis failed") from None

    async def _request(self, connection, text: str, *, on_chunk=None) -> SpokenAudio:
        response_requested = False
        response_finished = False
        response_id = None
        pcm = bytearray()
        audio_bytes = 0
        transcript = None
        content_identity = None
        event_count = 0
        try:
            try:
                await connection.session.update(session={
                    "type": "realtime",
                    "output_modalities": ["audio"],
                    "instructions": (
                        "Read the user's text aloud exactly as provided. "
                        "Do not add, omit, answer, translate, or explain anything. "
                        "Speak natural metropolitan French in a bright, lively "
                        "young-adult feminine manner; never sound childish or shrill. "
                        "Stress the key word, briefly mark a contrast or punchline when present, "
                        "then release the ending. Preserve the selected pace and the exact words. "
                        + voice_direction(self.intent)
                    ),
                    "audio": {"input": {"turn_detection": None},
                              "output": {"format": {"type": "audio/pcm", "rate": 24000},
                                         "voice": self.voice, "speed": self.speed}},
                })
            except asyncio.CancelledError:
                raise
            except Exception:
                raise _PreflightTransportFailure("Realtime preflight failed") from None
            while True:
                event_count += 1
                if event_count > 10_000:
                    raise RealtimeTTSError("Too many realtime events")
                try:
                    async with asyncio.timeout(self.timeout_seconds):
                        event = await connection.recv()
                except asyncio.CancelledError:
                    raise
                except Exception:
                    raise _PreflightTransportFailure("Realtime preflight failed") from None
                kind = _field(event, "type")
                if kind == "error":
                    raise RealtimeTTSError("Realtime session rejected")
                if kind == "session.updated":
                    session = _field(event, "session")
                    audio = _field(session, "audio")
                    output = _field(audio, "output")
                    fmt = _field(output, "format")
                    if (_field(session, "type") != "realtime"
                            or _field(session, "output_modalities") != ["audio"]
                            or _field(fmt, "type") != "audio/pcm"
                            or _field(fmt, "rate") != 24000
                            or _field(output, "voice") != self.voice
                            or _field(output, "speed") != self.speed):
                        raise RealtimeTTSError("Realtime audio settings not confirmed")
                    break

            # Out-of-band response avoids carrying dialogue history. Only the
            # handshake can be retried; nothing after response.create is retried
            # because the remote end may already have billed or spoken audio.
            await connection.response.create(response={
                "conversation": "none", "output_modalities": ["audio"],
                "max_output_tokens": 4096,
                "metadata": {"purpose": "jade_tts"},
                "input": [{"type": "message", "role": "user",
                           "content": [{"type": "input_text", "text": text}]}],
            })
            response_requested = True
            while True:
                event_count += 1
                if event_count > 10_000:
                    raise RealtimeTTSError("Too many realtime events")
                async with asyncio.timeout(self.timeout_seconds):
                    event = await connection.recv()
                kind = _field(event, "type")
                if kind == "error":
                    raise RealtimeTTSError("Realtime response rejected")
                if kind == "response.created":
                    response = _field(event, "response")
                    metadata = _field(response, "metadata")
                    candidate = _field(response, "id")
                    if (_field(metadata, "purpose") != "jade_tts"
                            or not isinstance(candidate, str) or not candidate
                            or response_id is not None):
                        raise RealtimeTTSError("Unexpected realtime response")
                    response_id = candidate
                elif kind == "response.output_audio.delta":
                    if not response_id or _field(event, "response_id") != response_id:
                        raise RealtimeTTSError("Unexpected audio response")
                    identity = (_field(event, "item_id"), _field(event, "output_index"),
                                _field(event, "content_index"))
                    if (not isinstance(identity[0], str) or not identity[0]
                            or type(identity[1]) is not int or type(identity[2]) is not int
                            or (content_identity is not None and identity != content_identity)):
                        raise RealtimeTTSError("Unexpected audio content")
                    content_identity = identity
                    delta = _field(event, "delta")
                    if (not isinstance(delta, str)
                            or len(delta) > ((self.max_audio_bytes - audio_bytes + 2) // 3) * 4):
                        raise RealtimeTTSError("Synthesized audio exceeds local limit")
                    try:
                        chunk = base64.b64decode(delta, validate=True)
                    except (ValueError, binascii.Error):
                        raise RealtimeTTSError("Invalid synthesized audio") from None
                    if audio_bytes + len(chunk) > self.max_audio_bytes:
                        raise RealtimeTTSError("Synthesized audio exceeds local limit")
                    audio_bytes += len(chunk)
                    if on_chunk is None:
                        pcm.extend(chunk)
                    elif chunk:
                        await on_chunk(chunk)
                elif kind == "response.output_audio_transcript.done":
                    if not response_id or _field(event, "response_id") != response_id:
                        raise RealtimeTTSError("Unexpected audio transcript")
                    identity = (_field(event, "item_id"), _field(event, "output_index"),
                                _field(event, "content_index"))
                    value = _field(event, "transcript")
                    if (not isinstance(identity[0], str) or not identity[0]
                            or type(identity[1]) is not int or type(identity[2]) is not int
                            or (content_identity is not None and identity != content_identity)
                            or transcript is not None
                            or not isinstance(value, str) or len(value) > 10_000):
                        raise RealtimeTTSError("Invalid audio transcript")
                    content_identity = identity
                    transcript = value
                elif kind == "response.done":
                    response = _field(event, "response")
                    if not response_id or _field(response, "id") != response_id:
                        raise RealtimeTTSError("Unexpected realtime completion")
                    response_finished = True
                    if _field(response, "status") != "completed":
                        raise RealtimeTTSError("Realtime response did not complete")
                    if transcript is None or not transcript.strip():
                        raise RealtimeTTSError("Synthesized audio transcript missing")
                    if self.verify_transcript and _words(transcript) != _words(text):
                        raise RealtimeTTSError("Synthesized wording differs from the text")
                    if not audio_bytes or audio_bytes % 2:
                        raise RealtimeTTSError("Invalid synthesized audio")
                    if on_chunk is not None:
                        timing = active_pcm_timing.get()
                        if timing is not None:
                            timing.mark_tts_completed()
                    return SpokenAudio(_wav(bytes(pcm)) if on_chunk is None else b"", transcript)
        finally:
            if response_requested and not response_finished:
                try:
                    cancel = connection.response.cancel
                    if response_id:
                        await asyncio.wait_for(cancel(response_id=response_id), timeout=1.0)
                    else:
                        await asyncio.wait_for(cancel(), timeout=1.0)
                except (Exception, asyncio.CancelledError):
                    # Closing the isolated connection is the final fallback.
                    pass
