"""STT microphone bridge, serialized against Jade speech playback."""
import asyncio
import secrets

from .messages import Incoming
from .orchestrator import Runtime, BusyTurn
from .provider_contracts import TranscriptionBackend


class VoiceInput:
    def __init__(self, services: TranscriptionBackend, runtime: Runtime, *, capture=None, audio_gate=None):
        from .microphone import MicrophoneCapture
        self.capture = capture or MicrophoneCapture()
        self.audio_gate = audio_gate
        self.services = services
        self.runtime = runtime
        self.segment = 0
        self.session_token = secrets.token_hex(8)

    async def once(self, duration=3.0) -> bool:
        if self.audio_gate is None:
            audio, generation = await self.capture(duration), None
        else:
            audio, generation = await self.audio_gate.capture(self.capture, duration)
        if audio is None:
            return False
        if self.audio_gate is not None and not await self.audio_gate.valid(generation):
            return False
        text = await self.services.transcribe_wav(audio)
        if not text:
            return False
        if self.audio_gate is not None and not await self.audio_gate.valid(generation):
            return False
        self.segment += 1
        try:
            work = await self.runtime.submit(Incoming(
                platform="microphone", author="Goldaj",
                channel="mic", message_id=f"mic-{self.session_token}-{self.segment}",
                text=text, force_reply=True))
        except BusyTurn:
            return False
        # Await only this microphone turn, including its playback, rather than
        # waiting for unrelated Twitch/Discord/mobile messages queued later.
        # This preserves echo protection without giving any source priority.
        if work.finished is not None:
            await work.finished
        return True

    async def loop(self, duration=3.0):
        while True:
            try:
                await self.once(duration)
            except asyncio.CancelledError:
                raise
            except Exception:
                # Never log raw microphone audio / transcript / API response body.
                import logging
                logging.getLogger("jade.microphone").warning(
                    "Microphone / transcription step failed")
                await asyncio.sleep(2)
