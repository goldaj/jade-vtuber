"""Ordered audio output and OBS subtitles; no third-party speech engine."""
import asyncio
import logging
import os
from pathlib import Path
import tempfile

from .avatar import child_environment
from .messages import Reply
from .openai_services import OpenAIServices
from .provider_contracts import SpeechBackend, checked_speech_result, explicit_pcm_factory
from .pitch_shift import shift_pcm, shift_wav
from .speech_limits import CLASSIC_TURN_SECONDS, PLAYBACK_TIMEOUT_SECONDS
from .turn_logging import observe_delivery
from .voice_gain import boost_wav

LOG = logging.getLogger("jade.output")


class AudioOutput:
    def __init__(self, mode="none"):
        if mode not in ("none", "ffplay"):
            raise ValueError("unsupported WAV output mode")
        self.mode = mode
        self.playback_observer = None

    def _observe(self, observer, event, data):
        if observer is not None:
            try:
                observer(event, data)
            except Exception:
                LOG.warning("Audio playback observer failed")

    async def play(self, data: bytes):
        if self.mode == "none":
            return
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as fp:
            fp.write(boost_wav(data))
            path = Path(fp.name)
        process = None
        spawn = None
        observer = self.playback_observer
        started = False
        try:
            spawn = asyncio.create_task(asyncio.create_subprocess_exec(
                "ffplay", "-nodisp", "-autoexit", "-loglevel", "error",
                str(path), stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL, env=child_environment(os.environ)))
            process = await asyncio.shield(spawn)
            started = True
            self._observe(observer, "start", data)
            status = await asyncio.wait_for(process.wait(), timeout=PLAYBACK_TIMEOUT_SECONDS)
            if status:
                raise RuntimeError("ffplay could not play the supplied WAV")
            observe_delivery("playback_completed", "local_audio", proof="ffplay_exit_zero")
        except BaseException:
            if process is None and spawn is not None and not spawn.cancelled():
                try:
                    process = await asyncio.shield(spawn)
                except Exception:
                    pass
            if process is not None and process.returncode is None:
                try:
                    process.terminate()
                except ProcessLookupError:
                    pass
                try:
                    await asyncio.wait_for(process.wait(), timeout=1)
                except asyncio.TimeoutError:
                    try:
                        process.kill()
                    except ProcessLookupError:
                        pass
                    try:
                        await asyncio.wait_for(process.wait(), timeout=1)
                    except asyncio.TimeoutError as exc:
                        raise RuntimeError("ffplay could not be stopped") from exc
            raise
        finally:
            if started:
                self._observe(observer, "end", data)
            # Windows may still have the WAV open if the process refused to stop.
            if process is None or process.returncode is not None:
                path.unlink(missing_ok=True)


class SpeechOutput:
    """Serialize physical voice resources and clear subtitles even on failure."""
    def __init__(self, services: SpeechBackend, player: AudioOutput,
                 subtitle_path: Path, secondary_player=None, audio_gate=None,
                 secondary_broadcast=False, early_timeout_seconds=CLASSIC_TURN_SECONDS, *, adapter_mode=False,
                 strict_routes=False):
        self.services = services
        # The explicit provider seam supports intent-aware adapters; legacy
        # callers and testing doubles retain their existing semantics.
        self.adapter_mode = adapter_mode
        self.strict_routes = strict_routes
        self.intent_aware = adapter_mode or isinstance(services, OpenAIServices)
        self.pitch_semitones = (getattr(getattr(services, "settings", None), "tts_pitch_semitones", 0.0)
                                if self.intent_aware else 0.0)
        self.player = player
        self.subtitle_path = Path(subtitle_path)
        self.lock = asyncio.Lock()
        self.secondary_player = secondary_player
        self.audio_gate = audio_gate
        if not 1 <= early_timeout_seconds <= CLASSIC_TURN_SECONDS:
            raise ValueError("invalid early voice deadline")
        # Keep the existing constructor argument. All classic routes share
        # the same bound, including the early sentence pipeline.
        self.turn_timeout_seconds = early_timeout_seconds
        # Kept for older callers. Private and Twitch-local origins remain
        # excluded from Discord regardless of this legacy flag.
        self.secondary_broadcast = True

    @staticmethod
    def _public_subtitles_allowed(source):
        """Only public-origin replies may reach the shared OBS text file."""
        platform = getattr(source, "platform", None)
        return platform not in ("microphone", "local_http", "mobile", "discord_voice") and not (
            platform == "discord" and getattr(source, "private_channel", False))

    def _delivery_context(self, source=None):
        """Take a playback snapshot, never promoting a private Discord DM to voice."""
        if self.strict_routes:
            # Production has already selected the physical destination.
            return None
        if getattr(source, "platform", None) in ("microphone", "local_http", "mobile", "twitch"):
            # Local/owner input and Twitch stream replies must not enter
            # an unrelated Discord voice channel.
            return None
        if (getattr(source, "platform", None) == "discord"
                and getattr(source, "private_channel", False)):
            return None
        get_context = getattr(self.secondary_player, "delivery_context", None)
        if not callable(get_context):
            return None
        try:
            return get_context()
        except Exception:
            LOG.warning("Discord voice delivery unavailable")
            return None

    def _subtitles_allowed(self, source):
        if self.strict_routes:
            from .output_router import OutputRouter
            return OutputRouter.public_subtitles(source)
        return self._public_subtitles_allowed(source)

    async def _play_other_source(self, wav, context):
        """Cancel stale Discord playback without interrupting the local player."""
        if context is None:
            return
        valid = getattr(self.secondary_player, "delivery_context_valid", None)
        play = getattr(self.secondary_player, "play_for_context", None)
        if not callable(valid) or not callable(play):
            return
        task = None
        try:
            if not valid(context):
                return
            task = asyncio.create_task(play(wav, context))
            while not task.done():
                if not valid(context):
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                    return
                await asyncio.wait({task}, timeout=0.05)
            if task.cancelled():
                return
            await task
        except asyncio.CancelledError:
            raise
        except Exception:
            # A Discord disconnect must not prevent a local or text reply.
            LOG.warning("Discord voice delivery failed")
        finally:
            if task is not None and not task.done():
                task.cancel()
            if task is not None:
                await asyncio.gather(task, return_exceptions=True)

    def _pcm_factory(self):
        if self.adapter_mode:
            return explicit_pcm_factory(self.services)
        # Native and historical callers retain their existing contract.
        factory = getattr(self.services, "stream_speech_pcm", None)
        return factory if callable(factory) else None

    def start_early(self, source):
        """Create an opt-in early voice turn if the runtime can actually stream."""
        if (source.platform != "discord_voice"
                or self.secondary_player is None
                or not callable(getattr(self.secondary_player, "play_pcm_stream_for_reply", None))
                or self._pcm_factory() is None):
            return None
        model = getattr(getattr(self.services, "settings", None), "tts_model", "")
        if not self.adapter_mode and not model.startswith(("gpt-realtime", "gpt-4o-realtime")):
            return None
        from .early_speech import EarlySpeechTurn
        return EarlySpeechTurn(self, source, max_seconds=self.turn_timeout_seconds)

    async def _speak_progressive(self, reply, context, require_session, *, discord_voice):
        """Use streaming only for Discord with no simultaneous local WAV player.

        The offline demo and local/dual output keep the original WAV adapter.
        One PCM iterator feeds exactly one Discord player and is cancelled
        whenever that player stops or its voice session is revoked.
        None means no PCM path selected; False means selected but unconfirmed.
        """
        if not discord_voice and getattr(self.player, "mode", None) != "none":
            return None
        # Discord PCM streams directly to the voice bridge. The local ffplay
        # setting is for microphone replies and must not block Discord streaming.
        stream_factory = self._pcm_factory()
        method_name = ("play_pcm_stream_for_reply" if discord_voice
                       else "play_pcm_stream_for_context")
        bridge_method = getattr(self.secondary_player, method_name, None)
        if not callable(stream_factory) or not callable(bridge_method):
            return None
        if not discord_voice and context is None:
            return None
        stream = (stream_factory(reply.text, intent=reply.intent)
                  if self.intent_aware
                  else stream_factory(reply.text))
        if stream is None:
            return None
        raw_stream = stream
        if self.pitch_semitones:
            stream = shift_pcm(stream, self.pitch_semitones)

        gated = False
        written = False
        played = False
        path = self.subtitle_path
        try:
            if discord_voice:
                require_session()
            if self.audio_gate is not None:
                await self.audio_gate.begin_speech()
                gated = True
            if discord_voice:
                require_session()
            path.parent.mkdir(parents=True, exist_ok=True)
            if self._subtitles_allowed(reply.source):
                tmp = path.with_name(path.name + ".tmp")
                tmp.write_text(reply.text, encoding="utf-8")
                tmp.replace(path)
            else:
                path.write_text("", encoding="utf-8")
            written = True
            if discord_voice:
                require_session()
                played = await bridge_method(stream, reply.source)
            else:
                valid = getattr(self.secondary_player, "delivery_context_valid", None)
                if not callable(valid) or not valid(context):
                    return False  # Destination revoked; never retry as WAV.
                played = await bridge_method(stream, context)
        finally:
            # A cancellation during aclose must not leave the microphone gate
            # or OBS text hanging; always run the remaining cleanup.
            try:
                close = getattr(stream, "aclose", None)
                if callable(close):
                    await close()
            finally:
                try:
                    if raw_stream is not stream:
                        close_raw = getattr(raw_stream, "aclose", None)
                        if callable(close_raw):
                            await close_raw()
                finally:
                    try:
                        if gated:
                            await self.audio_gate.end_speech()
                    finally:
                        if written:
                            path.write_text("", encoding="utf-8")
        if discord_voice and played is True:
            require_session()
            acknowledge = getattr(self.secondary_player, "mark_voice_reply_played", None)
            if callable(acknowledge):
                acknowledge(reply.source)
        return played is True

    async def speak_stream(self, reply: Reply, binding, *, valid, observer=None):
        """One synthesis and one explicitly bound Discord destination.

        Prefer the existing progressive PCM path when supported; never retry
        a started or failed stream as WAV. No local/IRC fallback or fabricated
        speaker. The caller retains its Runtime Work and shared audio lane.
        """
        bridge = self.secondary_player

        def require():
            if (bridge is None or not valid()
                    or reply.source.stream_session_id != binding.identifier
                    or not binding.accepts(reply.source)
                    or reply.source.platform not in ("twitch", "discord_voice")
                    or not bridge.delivery_context_valid(binding.transport)):
                raise PermissionError("Stream voice association expired")

        async def guarded(action):
            require()
            task = asyncio.create_task(action())
            try:
                while not task.done():
                    require()
                    await asyncio.wait({task}, timeout=.05)
                require()
                return task.result()
            finally:
                if not task.done():
                    task.cancel()
                await asyncio.gather(task, return_exceptions=True)

        async with asyncio.timeout(self.turn_timeout_seconds), self.lock:
            require()
            stream = None
            raw_stream = None
            gated = False
            written = False
            path = self.subtitle_path
            try:
                factory = self._pcm_factory()
                play_pcm = getattr(bridge, "play_pcm_stream_for_context", None)
                if factory is not None and callable(play_pcm):
                    raw_stream = (factory(reply.text, intent=reply.intent)
                                  if self.intent_aware else factory(reply.text))
                    stream = raw_stream
                    if stream is not None and self.pitch_semitones:
                        stream = shift_pcm(stream, self.pitch_semitones)
                if stream is None:
                    wav, spoken_text = await guarded(lambda: self._synthesize_wav(reply))
                else:
                    # Streaming TTS does not provide verified transcript timing.
                    spoken_text = reply.text
                if self.audio_gate is not None:
                    await self.audio_gate.begin_speech()
                    gated = True
                require()
                # Preserve the existing public-Twitch-only subtitle policy.
                # A bound Discord voice turn is not permission to publish text.
                path.parent.mkdir(parents=True, exist_ok=True)
                if self._subtitles_allowed(reply.source):
                    tmp = path.with_name(path.name + ".tmp")
                    tmp.write_text(spoken_text, encoding="utf-8")
                    tmp.replace(path)
                else:
                    path.write_text("", encoding="utf-8")
                written = True
                options = {} if observer is None else {"observer": observer}
                if stream is None:
                    played = await guarded(lambda: bridge.play_for_context(
                        wav, binding.transport, **options))
                else:
                    played = await guarded(lambda: play_pcm(
                        stream, binding.transport, **options))
                if played is not True:
                    raise RuntimeError("Stream Discord playback not confirmed")
            finally:
                try:
                    close = getattr(stream, "aclose", None)
                    if callable(close):
                        await close()
                finally:
                    try:
                        # The pitch wrapper may never have been iterated if the
                        # destination was revoked before playback began.
                        if raw_stream is not stream:
                            close_raw = getattr(raw_stream, "aclose", None)
                            if callable(close_raw):
                                await close_raw()
                    finally:
                        try:
                            if gated:
                                await self.audio_gate.end_speech()
                        finally:
                            if written:
                                path.write_text("", encoding="utf-8")
            # Confirm only after the output resources have been released,
            # and never acknowledge a revoked association.
            require()
            recorded = False
            if reply.source.platform == "discord_voice":
                acknowledge = getattr(bridge, "mark_voice_reply_played", None)
                if callable(acknowledge):
                    recorded = acknowledge(reply.source) is True
            if not recorded:
                observe_delivery("playback_completed", "discord_voice", proof="discord_audio_consumer")
            return True

    async def _synthesize_wav(self, reply):
        rich_synthesis = getattr(type(self.services), "synthesize_speech", None)
        if self.adapter_mode:
            spoken = await self.services.synthesize_speech(reply.text, intent=reply.intent)
            wav, spoken_text = checked_speech_result(spoken)
        elif callable(rich_synthesis):
            spoken = await rich_synthesis(
                self.services, reply.text, intent=reply.intent
            ) if self.intent_aware else await rich_synthesis(
                self.services, reply.text
            )
            wav, spoken_text = spoken.audio, spoken.transcript
        else:
            wav = await self.services.synthesize_wav(reply.text)
            spoken_text = reply.text
        if self.pitch_semitones:
            wav = await shift_wav(wav, self.pitch_semitones)
        return wav, spoken_text

    async def speak(self, reply: Reply):
        async with asyncio.timeout(self.turn_timeout_seconds), self.lock:
            discord_voice = reply.source.platform == "discord_voice"
            if reply.source.platform == "twitch" and getattr(self.player, "mode", None) != "ffplay":
                raise RuntimeError("Twitch voice requires local audio output")
            context = None if discord_voice else self._delivery_context(reply.source)
            # A Discord DM may be answered in text (and locally if configured),
            # but never broadcast into a potentially unrelated public voice call.
            if (reply.source.platform == "discord"
                    and reply.source.private_channel and context is None
                    and getattr(self.player, "mode", None) == "none"):
                return  # Do not pay for speech that has no permitted destination.
            muted = getattr(self.secondary_player, "voice_muted", None)
            if (not discord_voice and context is None and getattr(self.player, "mode", None) == "none"
                    and callable(muted) and muted()):
                return  # Discord is muted and there is no local audible output.

            def require_session():
                # Discord voice is a private, revocable session.  Fail closed
                # even for local audio and OBS, before exposing its response.
                authorize = getattr(self.secondary_player, "reply_authorized", None)
                if not callable(authorize) or not authorize(reply.source):
                    raise PermissionError("Discord voice reply session is not authorized")

            if discord_voice:
                require_session()
            progressive = await self._speak_progressive(
                reply, context, require_session, discord_voice=discord_voice)
            if progressive is not None:
                return progressive
            # New adapters can report the words actually spoken; legacy service
            # doubles still provide synthesize_wav only.
            wav, spoken_text = await self._synthesize_wav(reply)
            if discord_voice:
                require_session()
            # OBS text source shows the whole phrase while the WAV plays.
            # Not character-accurate alignment: OpenAI speech WAV returns no
            # guaranteed per-character timing. Never fake precision.
            path = self.subtitle_path
            gated = False
            subtitle_written = False
            discord_played = False
            try:
                if self.audio_gate is not None:
                    await self.audio_gate.begin_speech()
                    gated = True
                if discord_voice:
                    require_session()
                path.parent.mkdir(parents=True, exist_ok=True)
                if not self._subtitles_allowed(reply.source):
                    # Keep private messages out of OBS text during local WAV playback.
                    path.write_text("", encoding="utf-8")
                else:
                    tmp = path.with_name(path.name + ".tmp")
                    tmp.write_text(spoken_text, encoding="utf-8")
                    tmp.replace(path)
                subtitle_written = True
                if discord_voice:
                    require_session()
                    finished = asyncio.Event()

                    async def play_discord_only():
                        nonlocal discord_played
                        try:
                            # Discord voice WAV fallback never plays into ffplay
                            # or local OBS audio.
                            discord_played = (await self.secondary_player.play_for_reply(
                                wav, reply.source)) is True
                        finally:
                            finished.set()

                    async def watch_session():
                        while not finished.is_set():
                            require_session()
                            try:
                                await asyncio.wait_for(finished.wait(), timeout=0.05)
                            except TimeoutError:
                                continue

                    async with asyncio.TaskGroup() as tasks:
                        tasks.create_task(play_discord_only())
                        tasks.create_task(watch_session())
                else:
                    if context is None:
                        await self.player.play(wav)
                    else:
                        async with asyncio.TaskGroup() as players:
                            players.create_task(self.player.play(wav))
                            players.create_task(self._play_other_source(wav, context))
            finally:
                try:
                    if gated:
                        await self.audio_gate.end_speech()
                finally:
                    if subtitle_written:
                        path.write_text("", encoding="utf-8")
            if discord_voice and discord_played:
                # The session may have been revoked during playback or while
                # releasing the local audio gate. The bridge checks it again.
                require_session()
                acknowledge = getattr(self.secondary_player, "mark_voice_reply_played", None)
                if callable(acknowledge):
                    acknowledge(reply.source)
            return discord_played if discord_voice else True
