"""The **only** speech/voice AI provider: OpenAI. Lazy SDK initialization."""
from io import BytesIO
from contextlib import aclosing


from .config import Settings
from .voice_identity import classic_voice
from .cognitive_feedback import supervised_pace
from .intent_engine import normalize_intent
from .responses_chat import ResponsesChat
from .openai_client import isolated_openai_client
from .realtime_tts import RealtimeTTS, SpokenAudio, RealtimeConnectionPool


class OpenAIServices:
    def __init__(self, settings: Settings, client=None):
        settings.validate()
        self.settings = settings
        self._supervised_identity = None
        if client is None:
            settings.require_openai()
            client = isolated_openai_client(settings)
        self.client = client
        self._responses = ResponsesChat(client, settings)
        self._stream_pool = RealtimeConnectionPool(client)

    def bind_supervised_identity(self, identity):
        # Trusted local composition; never supplied by a model.
        self._supervised_identity = identity

    def _speech_mapping(self, intent):
        pace = None
        if self._supervised_identity is not None:
            pace = supervised_pace(self._supervised_identity.snapshot().rules)
        return classic_voice(self.settings, intent=normalize_intent(intent), pace=pace)

    async def close(self):
        try:
            # Finish any scheduled local SQLite writes before closing provider
            # resources. Dialogue turns never await these writes.
            await self._responses.close()
        finally:
            try:
                await self._stream_pool.close()
            finally:
                await self.client.close()

    async def complete(self, messages: list[dict[str, str]]) -> str:
        return await self._responses.complete(messages)

    async def select_live_expression(self, context):
        return await self._responses.select_live_expression(context)

    async def complete_stream(self, messages: list[dict[str, str]]):
        async with aclosing(self._responses.complete_stream(messages)) as stream:
            async for fragment in stream:
                yield fragment

    async def complete_with_tools(self, messages, memory_action) -> str:
        return await self._responses.complete_with_tools(messages, memory_action)

    async def complete_stream_with_tools(self, messages, memory_action):
        async with aclosing(self._responses.complete_stream_with_tools(
                messages, memory_action)) as stream:
            async for fragment in stream:
                yield fragment

    async def transcribe_wav(self, audio: bytes) -> str:
        if not isinstance(audio, bytes) or not 44 <= len(audio) <= 20_000_000:
            raise ValueError("recorded WAV missing or exceeds local limit")
        # An in-memory WAV avoids exposing recorded user audio to a public file.
        memory = BytesIO(audio)
        memory.name = "speech.wav"
        # gpt-transcribe uses the plural languages field; older models use
        # the singular language field. extra_body also supports older SDKs.
        language = (
            {"extra_body": {"languages": ["fr"]}}
            if self.settings.stt_model == "gpt-transcribe"
            else {"language": "fr"}
        )
        result = await self.client.audio.transcriptions.create(
            model=self.settings.stt_model,
            file=memory,
            **language,
        )
        value = result.text
        if not isinstance(value, str):
            raise ValueError("OpenAI STT returned no text")
        return value.strip()

    async def synthesize_speech(self, text: str, *, intent="neutral") -> SpokenAudio:
        """Return the audio and spoken text without issuing a second request."""
        if not isinstance(text, str) or not 1 <= len(text) <= 4096:
            raise ValueError("invalid OpenAI TTS length")
        mapping = self._speech_mapping(intent)
        if self.settings.tts_model.startswith(("gpt-realtime", "gpt-4o-realtime")):
            # Preserve legacy mock/caller behavior when intent is neutral.
            intent_options = {"intent": intent} if intent != "neutral" else {}
            return await RealtimeTTS(
                self.client, model=self.settings.tts_model, voice=mapping.voice,
                speed=mapping.speed,
                timeout_seconds=self.settings.timeout_seconds, verify_transcript=False,
                connection_pool=self._stream_pool, **intent_options,
            ).synthesize(text)
        # WAV output permits decoding/playing with no additional TTS engine.
        response = await self.client.audio.speech.create(
            model=self.settings.tts_model,
            voice=mapping.voice,
            input=text,
            response_format="wav",
            speed=mapping.speed,
        )
        data = response.content
        if not isinstance(data, bytes) or not data:
            raise ValueError("OpenAI TTS returned no audio")
        # The legacy Speech API does not return a separate spoken transcript.
        return SpokenAudio(data, text)

    @property
    def supports_streaming(self) -> bool:
        return self.settings.tts_model.startswith(("gpt-realtime", "gpt-4o-realtime"))

    def stream_speech_pcm(self, text: str, *, intent="neutral"):
        """Return a single-request async PCM iterator for realtime TTS.

        Callers consume and close this stream within the active voice session.
        Legacy Speech API models deliberately retain the buffered WAV path.
        """
        if not isinstance(text, str) or not 1 <= len(text) <= 4096:
            raise ValueError("invalid OpenAI TTS length")
        if not self.supports_streaming:
            return None
        mapping = self._speech_mapping(intent)
        intent_options = {"intent": intent} if intent != "neutral" else {}
        return RealtimeTTS(
            self.client, model=self.settings.tts_model, voice=mapping.voice,
            speed=mapping.speed,
            timeout_seconds=self.settings.timeout_seconds, verify_transcript=False,
            connection_pool=self._stream_pool, **intent_options,
        ).stream_pcm(text)

    async def synthesize_wav(self, text: str) -> bytes:
        """Compatibility for callers that only need the WAV."""
        return (await self.synthesize_speech(text)).audio
