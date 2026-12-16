"""Discord PCM transport; STT/TTS remain OpenAI only.

The active open bridge handles every audible source except Jade itself.
Incoming audio is segmented in memory and is never stored to disk. The base
bridge retains the historical participant-restricted mode for older callers.
"""
import asyncio
import os
from dataclasses import dataclass, replace
from contextvars import copy_context
from collections.abc import Mapping
from io import BytesIO
from pathlib import Path
import tempfile
import threading
import time
import secrets
import struct
import wave

from .messages import Incoming
from .discord_pcm import DiscordPCMBuffer, make_discord_source
from .voice_gain import boost_wav
from .pcm_timing import PCMProgressTiming, active_pcm_timing
from .speech_limits import MAX_PLAYBACK_PCM_BYTES, PLAYBACK_TIMEOUT_SECONDS, PCM_DRAIN_SECONDS
from .orchestrator import Work, BusyTurn
from .voice_turns import PcmTurnSegmenter
from .voice_decision import ConversationTurnDecider
from .group_context import speech_words, voice_addressee
from .turn_logging import observe_delivery

PCM_CHUNK_BYTES = 48000 * 2 * 2 * 2  # 2 sec × stereo × signed 16-bit
MAX_PENDING_USERS = 12
MAX_TURN_BYTES = 48000 * 4 * 20
MAX_ASSEMBLY_BYTES = 48000 * 4 * 40
MAX_ASSEMBLY_SECONDS = 25


def _ffmpeg_source(path):
    """Use discord.py's normal PCM player without passing it credentials."""
    import discord
    from .avatar import child_environment

    class IsolatedFFmpegAudio(discord.FFmpegPCMAudio):
        def _spawn_process(self, args, **kwargs):
            kwargs["env"] = child_environment(os.environ)
            return super()._spawn_process(args, **kwargs)

    return IsolatedFFmpegAudio(str(path))


@dataclass(frozen=True, repr=False)
class _VoiceChunk:
    user_id: int
    author: str
    pcm: bytes
    generation: int
    session_id: str
    audio_epoch: int = 0
    during_playback: bool = False
    finished: float = 0.0


@dataclass(frozen=True, repr=False)
class _DeliveryContext:
    generation: int
    session_id: str
    channel_id: int
    connection: object


def pcm_48k_stereo_wav(data: bytes) -> bytes:
    if not data or len(data) % 4:
        raise ValueError("invalid 48 kHz stereo PCM")
    return _wav48(data, 2)


def _wav48(data, channels):
    out = BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(48000)
        wav.writeframes(data)
    return out.getvalue()


def _trim_digital_tail(data: bytes) -> bytes:
    """Shorten digital silence only, keeping every nonzero sample."""
    if not data or len(data) % 4:
        raise ValueError("invalid 48 kHz stereo PCM")
    # Keep 120 ms of padding and all nonzero samples, including very quiet
    # final consonants. Round up to a whole pair of 16-bit samples.
    end = (len(data.rstrip(b"\0")) + 3) & ~3
    return data[:end + 48_000 * 4 * 120 // 1000]


def _speech_upload(data: bytes) -> bytes:
    """Send an exact dual mono recording once, at the native rate."""
    data = _trim_digital_tail(data)
    if data[::4] != data[2::4] or data[1::4] != data[3::4]:
        return pcm_48k_stereo_wav(data)
    return _wav48(memoryview(data).cast("h")[::2].tobytes(), 1)


def _expects_continuation(text: str) -> bool:
    """Only strong signs of unfinished syntax, never a complete question."""
    end = text.rstrip()
    if not end or len(end) > 2000 or end.endswith(("?", "!", "？")):
        return False
    if end.endswith(("…", "...")):
        return len(speech_words(end[-80:]).split()) >= 3
    if end.endswith("."):
        return False
    words = speech_words(end[-80:])
    if len(words.split()) < 3:
        return False
    return words.endswith((" parce que", " est ce que", " j aimerais que", " je voudrais que",
                           " en train de", " afin de", " pour que", " ainsi que", " est ce qu",
                           " si jamais", " a propos de", " est que", " et puis", " qu on",
                           " a partir de", " si tu", " pour le", " pour la", " sur le", " sur la",
                           " de la", " dans le", " dans la", " tu peux", " je veux"))


def _nearby_suffix(first, second):
    if (second is None or second.user_id != first.user_id or first.generation != second.generation
            or second.session_id != first.session_id or first.audio_epoch != second.audio_epoch
            or first.during_playback or second.during_playback
            or len(first.pcm) + len(second.pcm) > MAX_TURN_BYTES):
        return False
    # The second chunk may itself contain a long phrase. Only the gap
    # between the end of one buffered chunk and the start of the next matters.
    gap = second.finished - first.finished
    return first.finished > 0 and 0 <= gap <= len(second.pcm) / 192_000 + .65


class DiscordVoiceBridge:
    _open_voice = False

    def __init__(self, services, runtime, channel_id: int, *, threshold=550,
                 authorized_user_ids=(), consent_confirmed=False, activity_detector=None):
        if type(channel_id) is not int or channel_id <= 0:
            raise ValueError("Discord voice channel must be positive")
        self.services, self.runtime = services, runtime
        self.channel_id = channel_id
        self.threshold = threshold
        self.activity_detector = activity_detector
        self.buffers = {}
        self.buffer_updated = {}
        self.buffers_lock = threading.Lock()
        self.lifecycle_lock = asyncio.Lock()
        self.pending = asyncio.Queue(maxsize=8)
        self.worker = None
        self.loop = None
        self.connection = None
        self.generation = 0
        self.authorized_user_ids = frozenset()
        self.consent_confirmed = False
        self.session_id = None
        self.own_bot_id = None
        self._participants = None
        self._following_chunk = None
        self._transcribing = None
        self._transcribing_generation = None
        self._transcribing_during_playback = False
        self._submitted = []
        self._classic_discarding = False
        self._playback_active = False
        # Optional non-blocking observer for downstream avatar animation.
        self.playback_observer = None
        self.last_pcm_metrics = None  # Last turn only; numeric, no user/audio data.
        self._audio_epoch = 0
        self._segmenter = PcmTurnSegmenter(max_users=MAX_PENDING_USERS, rms_threshold=threshold,
                                           activity_detector=activity_detector, adaptive=True)
        self._decider = ConversationTurnDecider()
        self._assemblies = {}
        self._playback_turns = set()
        self._discard_turns = set()
        self._authors = {}
        self._turn_ids = {}
        self._poller = None
        self._scheduled = 0
        if authorized_user_ids or consent_confirmed:
            self.set_session(authorized_user_ids, consent_confirmed=consent_confirmed)

    def voice_conversation_id(self, user_id, session_id):
        """Route an already-authorized vocal turn to a per-person history."""
        from .discord_conversation import conversation_id
        with self.buffers_lock:
            if (not self.consent_confirmed or not session_id
                    or self.session_id != session_id or self.connection is None
                    or not self._speaker_allowed_locked(user_id)):
                return None
            channel = getattr(self.connection, "channel", None)
            voice_id = getattr(channel, "id", None)
            guild_id = getattr(getattr(channel, "guild", None), "id", None)
        return conversation_id(guild_id, voice_id, session_id, user_id)

    def linked_text_conversation_id(self, guild_id, text_channel_id, user_id):
        """Only native text chat *inside the same voice channel* can share history.

        No DM, unrelated guild channel or user outside the voice call is
        promoted to the voice context. This key never grants audio access.
        """
        from .discord_conversation import conversation_id
        if not all(type(x) is int and x > 0 for x in
                   (guild_id, text_channel_id, user_id)):
            return None
        with self.buffers_lock:
            if (not self.consent_confirmed or not self.session_id
                    or self.connection is None or not self._speaker_allowed_locked(user_id)):
                return None
            connection = self.connection
            session_id = self.session_id
            generation = self.generation
            channel = getattr(connection, "channel", None)
            if (getattr(channel, "id", None) != text_channel_id
                    or getattr(getattr(channel, "guild", None), "id", None) != guild_id):
                return None
        try:
            members = getattr(channel, "members", None)
            if not isinstance(members, (list, tuple)):
                return None
            matches = [m for m in members if getattr(m, "id", None) == user_id
                       and getattr(m, "bot", True) is False]
            if len(matches) != 1:
                return None
            if not self._open_voice and not self._members_authorized(channel):
                return None
        except Exception:
            return None
        with self.buffers_lock:
            if (self.connection is not connection or self.session_id != session_id
                    or self.generation != generation or not self.consent_confirmed):
                return None
        return conversation_id(guild_id, text_channel_id, session_id, user_id)

    def set_session(self, authorized_user_ids, *, consent_confirmed, _expected=None):
        """Replace the authorized participants; revoke the prior session immediately.

        The caller must obtain informed consent outside this method. Identity
        display names do not grant permission. A fresh random session also
        prevents conversation history from being reused across sessions.
        """
        if type(consent_confirmed) is not bool or isinstance(authorized_user_ids, (str, bytes)):
            raise ValueError("explicit Discord voice consent and user IDs required")
        try:
            ids = tuple(authorized_user_ids)
        except TypeError:
            raise ValueError("explicit Discord voice consent and user IDs required") from None
        if len(ids) > 100 or any(type(uid) is not int or uid <= 0 for uid in ids):
            raise ValueError("invalid Discord voice user IDs")
        allowed = frozenset(ids) if consent_confirmed else frozenset()
        participants = None
        if allowed and self.connection is not None:
            participants = self._snapshot_humans(
                getattr(self.connection, "channel", None), allowed, self.own_bot_id)
            if participants is None:
                self.set_session([], consent_confirmed=False)
                raise ValueError("Discord voice participants are not authorized")
        with self.buffers_lock:
            if _expected is not None and (self.generation, self.session_id) != _expected:
                return False
            if self.session_id:
                self._decider.revoke(self.session_id)
            self._clear_turns_locked()
            self.generation += 1
            self.last_pcm_metrics = None  # Old session statistics are no longer current.
            generation = self.generation
            self.buffers.clear()
            self.buffer_updated.clear()
            self.authorized_user_ids = allowed
            self.consent_confirmed = consent_confirmed and bool(allowed)
            self.session_id = secrets.token_hex(16) if self.consent_confirmed else None
            self._participants = participants
            loop = self.loop
            connection = self.connection
        # The prior session is invalidated synchronously. Stop its current audio
        # immediately rather than waiting for STT/worker cleanup or disconnect.
        if connection is not None:
            try:
                running = asyncio.get_running_loop()
            except RuntimeError:
                running = None
            if loop is not None and running is not loop:
                try:
                    loop.call_soon_threadsafe(self._stop_playback, connection)
                except RuntimeError:
                    pass
            else:
                self._stop_playback(connection)
        if loop is not None:
            try:
                loop.call_soon_threadsafe(self._purge_stale, generation)
                if not allowed:
                    loop.call_soon_threadsafe(self._close_revoked, generation)
            except RuntimeError:
                pass  # A closed loop cannot process more audio.
        return True

    @staticmethod
    def _stop_playback(connection):
        # VoiceRecvClient.stop() stops reception as well as playback. Keep the
        # receive sink alive after a reply or a move to another voice channel.
        stop = getattr(connection, "stop_playing", None)
        if not callable(stop):
            stop = getattr(connection, "stop", None)
        if callable(stop):
            try:
                stop()
            except Exception:
                import logging
                logging.getLogger("jade.discord.voice").warning("Discord voice playback stop failed")

    def _close_revoked(self, generation):
        task = asyncio.create_task(self._close_if_revoked(generation))
        def finish(result):
            if not result.cancelled() and result.exception() is not None:
                import logging
                logging.getLogger("jade.discord.voice").warning("Discord voice revocation cleanup failed")
        task.add_done_callback(finish)

    async def _close_if_revoked(self, generation):
        async with self.lifecycle_lock:
            with self.buffers_lock:
                should_close = (generation == self.generation and not self.consent_confirmed
                                and self.connection is not None)
            if should_close:
                await self._close_locked()

    def _allowed(self, user_id, generation, session_id):
        with self.buffers_lock:
            return (self.consent_confirmed and self.session_id == session_id
                    and self.generation == generation and self._speaker_allowed_locked(user_id))

    def _speaker_allowed_locked(self, user_id):
        return user_id in self.authorized_user_ids

    def _playback_speaker_valid_locked(self, user_id):
        return self._speaker_allowed_locked(user_id)

    @staticmethod
    def _snapshot_allowed(channel, authorized_user_ids, own_bot_id):
        try:
            return DiscordVoiceBridge._snapshot_allowed_checked(channel, authorized_user_ids, own_bot_id)
        except Exception:
            # Voice cache may change concurrently with the audio receiver thread.
            # Missing/inconsistent state or a read error must never permit capture.
            return False

    @staticmethod
    def _snapshot_allowed_checked(channel, authorized_user_ids, own_bot_id):
        members = getattr(channel, "members", None)
        states = getattr(channel, "voice_states", None)
        channel_id = getattr(channel, "id", None)
        if (type(own_bot_id) is not int or own_bot_id <= 0
                or not isinstance(members, (list, tuple)) or not isinstance(states, Mapping)
                or type(channel_id) is not int or channel_id <= 0):
            return False
        state_ids = set()
        for uid, state in states.items():
            if (type(uid) is not int or uid <= 0 or state is None
                    or getattr(getattr(state, "channel", None), "id", None) != channel_id):
                return False
            state_ids.add(uid)
        humans = []
        member_ids = set()
        for member in members:
            bot = getattr(member, "bot", None)
            uid = getattr(member, "id", None)
            if type(bot) is not bool or type(uid) is not int or uid <= 0 or uid in member_ids:
                return False
            member_ids.add(uid)
            if uid == own_bot_id and not bot:
                return False
            if bot and uid != own_bot_id:
                return False
            if not bot:
                humans.append(uid)
        return (state_ids == member_ids and bool(humans)
                and all(uid in authorized_user_ids for uid in humans))

    def _members_authorized(self, channel):
        """Require a complete, non-empty authorized human membership snapshot."""
        with self.buffers_lock:
            allowed = self.authorized_user_ids if self.consent_confirmed else frozenset()
            own_bot_id = self.own_bot_id
        return bool(allowed) and self._snapshot_allowed(channel, allowed, own_bot_id)

    @staticmethod
    def _snapshot_humans(channel, allowed, own_bot_id):
        if not DiscordVoiceBridge._snapshot_allowed(channel, allowed, own_bot_id):
            return None
        try:
            humans = frozenset(member.id for member in channel.members if not member.bot)
            if (not DiscordVoiceBridge._snapshot_allowed(channel, allowed, own_bot_id)
                    or humans != frozenset(member.id for member in channel.members if not member.bot)):
                return None
            return humans
        except Exception:
            return None

    def _capture_authorized(self, user_id, generation=None, session_id=None, audio_epoch=None):
        """Recheck the entire channel before buffering, queuing and STT.

        Called on the Discord audio thread as well as the event loop. A cache
        read exception or an unresolved/new participant revokes the session;
        no provider or cache exception is exposed.
        """
        with self.buffers_lock:
            if (not self.consent_confirmed or (self._playback_active and not self._open_voice)
                    or (generation is not None and generation != self.generation)
                    or (session_id is not None and session_id != self.session_id)
                    or (audio_epoch is not None and audio_epoch != self._audio_epoch)):
                return False
            observed_generation = self.generation
            observed_session = self.session_id
            connection = self.connection
            allowed = self.authorized_user_ids
            own_bot_id = self.own_bot_id
            participants = self._participants
        try:
            humans = (self._snapshot_humans(getattr(connection, "channel", None), allowed, own_bot_id)
                      if connection is not None else None)
            valid = (humans is not None and user_id in humans
                     and (participants is None or participants == humans))
        except Exception:
            valid = False
        if not valid:
            self.set_session([], consent_confirmed=False,
                             _expected=(observed_generation, observed_session))
            return False
        with self.buffers_lock:
            if (self._participants is None and self.generation == observed_generation
                    and self.session_id == observed_session and self.connection is connection):
                self._participants = humans
            return (self.consent_confirmed and not self._playback_active
                    and (audio_epoch is None or audio_epoch == self._audio_epoch)
                    and self.generation == observed_generation
                    and self.session_id == observed_session and self.connection is connection
                    and user_id in self.authorized_user_ids and self._participants == humans)

    def _playback_authorized(self, connection, generation, session_id):
        with self.buffers_lock:
            if (not self.consent_confirmed or self.generation != generation
                    or self.session_id != session_id or self.connection is not connection):
                return False
            allowed = self.authorized_user_ids
            own_bot_id = self.own_bot_id
            participants = self._participants
        humans = self._snapshot_humans(getattr(connection, "channel", None), allowed, own_bot_id)
        if not allowed or humans is None or (participants is not None and participants != humans):
            self.set_session([], consent_confirmed=False, _expected=(generation, session_id))
            return False
        with self.buffers_lock:
            if (self._participants is None and self.generation == generation
                    and self.session_id == session_id and self.connection is connection):
                self._participants = humans
            return (self.consent_confirmed and self.generation == generation
                    and self.session_id == session_id and self.connection is connection
                    and self._participants == humans)

    async def _require_playback_authorization(self, connection, generation, session_id):
        if not self._playback_authorized(connection, generation, session_id):
            self.set_session([], consent_confirmed=False, _expected=(generation, session_id))
            async with self.lifecycle_lock:
                with self.buffers_lock:
                    revoked = (self.generation == generation + 1 and not self.consent_confirmed
                               and self.session_id is None and self.connection is connection)
                if revoked:
                    await self._close_locked()
            raise PermissionError("Discord voice playback authorization is no longer valid")

    async def voice_state_changed(self, member, before, after, *, own_bot_id=None):
        """Revoke on human membership changes or this bot leaving the channel."""
        bot = getattr(member, "bot", None)
        before_id = getattr(getattr(before, "channel", None), "id", None)
        after_id = getattr(getattr(after, "channel", None), "id", None)
        if before_id == after_id or self.channel_id not in (before_id, after_id):
            return
        if (bot is True and type(own_bot_id) is int
                and getattr(member, "id", None) == own_bot_id and after_id == self.channel_id):
            return  # This bot joining is the expected completion of connect().
        with self.buffers_lock:
            active = self.consent_confirmed
            generation, session_id = self.generation, self.session_id
        if active:
            revoked = self.set_session([], consent_confirmed=False,
                                       _expected=(generation, session_id))
            if revoked:
                await self._close_if_revoked(generation + 1)

    def _purge_stale(self, generation):
        """Drop revoked queued audio and cancel any no-longer-authorized STT."""
        with self.buffers_lock:
            if generation != self.generation:
                return
            if self._transcribing is not None and self._transcribing_generation != generation:
                self._transcribing.cancel()
            retained_work = []
            for work_generation, work in self._submitted:
                if work_generation != generation:
                    self.runtime.cancel_work(work)
                else:
                    retained_work.append((work_generation, work))
            self._submitted = retained_work
            retained = []
            while True:
                try:
                    item = self.pending.get_nowait()
                except asyncio.QueueEmpty:
                    break
                self.pending.task_done()
                if isinstance(item, _VoiceChunk) and item.generation == generation:
                    retained.append(item)
            for item in retained:
                self.pending.put_nowait(item)

    def _clear_turns_locked(self):
        self._segmenter.revoke()
        self._assemblies.clear()
        self._playback_turns.clear()
        self._discard_turns.clear()
        self._authors.clear()
        self._turn_ids.clear()

    def _collect_turns_locked(self, turns, now):
        """Join partials under fixed per-turn, aggregate and time limits."""
        ready = []
        for turn in turns:
            uid = int(turn.user_id)
            if uid in self._discard_turns:
                if not turn.partial:
                    self._discard_turns.discard(uid)
                continue
            previous = self._assemblies.get(uid)
            if previous is None:
                started, data = now, bytearray()
            else:
                started, data = previous
            used = sum(len(value[1]) for value in self._assemblies.values())
            if (now - started > MAX_ASSEMBLY_SECONDS
                    or len(data) + len(turn.pcm) > MAX_TURN_BYTES
                    or used + len(turn.pcm) > MAX_ASSEMBLY_BYTES):
                self._assemblies.pop(uid, None)
                if turn.partial:
                    self._discard_turns.add(uid)
                continue
            data.extend(turn.pcm)
            if turn.partial:
                self._assemblies[uid] = (started, data)
            else:
                self._assemblies.pop(uid, None)
                author = self._authors.get(uid)
                if data and author:
                    ready.append(_VoiceChunk(uid, author, bytes(data), self.generation,
                                             self.session_id, self._audio_epoch,
                                             self._playback_active or uid in self._playback_turns,
                                             finished=now))
        for turn in turns:
            uid = int(turn.user_id)
            if (turn.user_id not in self._segmenter.active_users and uid not in self._assemblies
                    and uid not in self._discard_turns):
                self._authors.pop(uid, None)
                self._playback_turns.discard(uid)
        return ready

    async def _poll_turns(self):
        while True:
            await asyncio.sleep(.1)
            with self.buffers_lock:
                users = list(self._segmenter.active_users)
                generation, session_id, epoch = self.generation, self.session_id, self._audio_epoch
            if not users or not all(self._capture_authorized(int(uid), generation, session_id, epoch)
                                    for uid in users):
                continue
            with self.buffers_lock:
                if (self.generation != generation or self.session_id != session_id
                        or self._audio_epoch != epoch or (self._playback_active and not self._open_voice)):
                    continue
                ready = self._collect_turns_locked(self._segmenter.poll(), time.monotonic())
                for uid in users:
                    if uid not in self._segmenter.active_users and int(uid) not in self._assemblies:
                        self._authors.pop(int(uid), None)
            for item in ready:
                self._accept(item)

    def _classic_busy(self):
        check = getattr(type(self.runtime), "classic_busy", None)
        return callable(check) and check(self.runtime, "discord_voice", str(self.channel_id))

    def _discard_classic_capture_locked(self):
        # Called under buffers_lock, including from the native receive thread.
        # Bump the epoch once per gap to invalidate scheduled chunks and STT
        # already underway; keep the chosen turn's delivery acknowledgement.
        if not self._classic_discarding:
            self._audio_epoch += 1
            self._segmenter.revoke()
            self._assemblies.clear()
            self._authors.clear()
            self._playback_turns.clear()
            self._discard_turns.clear()
            self._classic_discarding = True

    def _accept(self, item):
        if self._classic_busy():
            return
        epoch = None if self._open_voice and item.during_playback else item.audio_epoch
        if (not self._capture_authorized(item.user_id, item.generation, item.session_id, epoch)
                or self.worker is None or self.worker.done()):
            return
        with self.buffers_lock:
            if (not self.consent_confirmed or (self._playback_active and not self._open_voice)
                    or item.generation != self.generation or item.session_id != self.session_id
                    or (epoch is not None and item.audio_epoch != self._audio_epoch)
                    or not self._speaker_allowed_locked(item.user_id)):
                return
            if self.pending.full():
                return  # Bound memory; drop overload rather than block receiver.
            self.pending.put_nowait(item)
            # Keep the first continuation only while the current STT runs.
            # Do not peek into asyncio's internal queue or wait for more PCM.
            if self._open_voice and self._transcribing is not None and self.pending.qsize() == 1:
                self._following_chunk = item

    def _accept_scheduled(self, item):
        try:
            self._accept(item)
        finally:
            with self.buffers_lock:
                self._scheduled -= 1

    def receive_pcm(self, user_id: int, author: str, pcm: bytes, *, stream_epoch=None):
        """Called by the voice receive thread, never blocks on OpenAI/network."""
        if (type(user_id) is not int or user_id <= 0 or not author
                or not isinstance(pcm, bytes) or len(pcm) % 4):
            return
        with self.buffers_lock:
            if stream_epoch is not None and stream_epoch != getattr(self, "stream_capture_epoch", None):
                return
            if self._classic_busy():
                self._discard_classic_capture_locked()
                return
            self._classic_discarding = False
            observed_generation = self.generation
            observed_session = self.session_id
            observed_audio_epoch = self._audio_epoch
        if not self._capture_authorized(user_id, observed_generation,
                                        observed_session, observed_audio_epoch):
            return
        with self.buffers_lock:
            if stream_epoch is not None and stream_epoch != getattr(self, "stream_capture_epoch", None):
                return
            if self._classic_busy():
                self._discard_classic_capture_locked()
                return
            if (not self.consent_confirmed or (self._playback_active and not self._open_voice)
                    or self.generation != observed_generation
                    or self.session_id != observed_session
                    or self._audio_epoch != observed_audio_epoch
                    or not self._speaker_allowed_locked(user_id)):
                return
            now = time.monotonic()
            self._authors[user_id] = author
            if self._open_voice and self._playback_active:
                self._playback_turns.add(user_id)
            try:
                turns = self._segmenter.feed(str(user_id), pcm[:PCM_CHUNK_BYTES], now=now)
            except ValueError:
                self._authors.pop(user_id, None)
                return
            ready = self._collect_turns_locked(turns, now)
            if str(user_id) not in self._segmenter.active_users and user_id not in self._assemblies:
                self._authors.pop(user_id, None)
                self._playback_turns.discard(user_id)
            loop = self.loop
        if loop is not None:
            for item in ready:
                with self.buffers_lock:
                    if self._scheduled >= 8:
                        continue
                    self._scheduled += 1
                try:
                    loop.call_soon_threadsafe(self._accept_scheduled, item)
                except RuntimeError:
                    with self.buffers_lock:
                        self._scheduled -= 1

    async def _transcribe_authorized(self, item):
        # Recheck when the task actually begins: session revocation can run
        # after task creation but before the coroutine gets CPU time.
        epoch = None if self._open_voice and (item.during_playback or
                                               self._transcribing_during_playback) else item.audio_epoch
        if self._classic_busy() or not self._capture_authorized(item.user_id, item.generation, item.session_id, epoch):
            return None
        wav = await asyncio.to_thread(_speech_upload, item.pcm)
        if self._classic_busy() or not self._capture_authorized(item.user_id, item.generation, item.session_id, epoch):
            return None
        return await self.services.transcribe_wav(wav)

    async def _consume(self):
        deferred = None
        while True:
            item = await self.pending.get()
            preceding, deferred = deferred, None
            try:
                if item is None:
                    return
                if (self._classic_busy() or not isinstance(item, _VoiceChunk)
                        or not self._capture_authorized(item.user_id, item.generation, item.session_id,
                            None if self._open_voice and item.during_playback else item.audio_epoch)):
                    continue
                # Speech captured over Jade's answer must never interrupt it.
                # Discard it without sending it to STT; a turn already being
                # transcribed when playback starts is discarded below as well.
                if item.during_playback:
                    continue
                self._transcribing_generation = item.generation
                self._transcribing_during_playback = item.during_playback
                self._transcribing = asyncio.create_task(self._transcribe_authorized(item))
                during_playback = item.during_playback
                try:
                    value = await self._transcribing
                except asyncio.CancelledError:
                    if asyncio.current_task().cancelling():
                        raise
                    continue  # Revocation cancels this STT, not the session worker.
                finally:
                    during_playback = during_playback or self._transcribing_during_playback
                    self._transcribing = None
                    self._transcribing_generation = None
                    self._transcribing_during_playback = False
                    following, self._following_chunk = self._following_chunk, None
                epoch = None if during_playback else item.audio_epoch
                if value and not self._classic_busy() and self._capture_authorized(item.user_id, item.generation, item.session_id, epoch):
                    if self._open_voice:
                        # Read-only Discord membership snapshot for solo-vs-group
                        # replies; this never excludes anyone from voice capture.
                        channel = getattr(self.connection, "channel", None)
                        members = getattr(channel, "members", None)
                        if isinstance(members, (list, tuple)):
                            humans = {member.id for member in members
                                      if type(getattr(member, "id", None)) is int
                                      and getattr(member, "bot", None) is False
                                      and member.id != self.own_bot_id}
                            participant_count = len(humans) if item.user_id in humans and 1 <= len(humans) <= 32 else 2
                        else:
                            participant_count = 2  # Unknown presence: never guess a solo room.
                    else:
                        channel = getattr(self.connection, 'channel', None)
                        try:
                            humans = frozenset(member.id for member in channel.members if not member.bot)
                        except Exception:
                            continue
                        if not self._capture_authorized(item.user_id, item.generation,
                                                        item.session_id, item.audio_epoch):
                            continue
                        try:
                            if humans != frozenset(member.id for member in channel.members if not member.bot):
                                continue
                        except Exception:
                            continue
                        participant_count = len(humans)
                    # Even a recognized stop word may belong to the surrounding
                    # conversation. Finish Jade's answer before accepting commands.
                    if during_playback:
                        continue
                    addressee = "group"
                    if self._open_voice and participant_count != 1:
                        addressee = voice_addressee(value, members, speaker=item.user_id)
                    if self._open_voice and addressee != "other":
                        if preceding is not None and preceding[0] is item:
                            _, initial, prefix, previous_address = preceding
                            # A new command (including a stop) must stand alone.
                            if (addressee != "jade" and not self._decider.is_control_command(value)
                                    and len(prefix) + 1 + len(value) <= 4000):
                                value = prefix.rstrip() + " " + value.lstrip()
                                item = replace(item, pcm=_trim_digital_tail(initial.pcm) + item.pcm)
                                addressee = previous_address
                        elif (not self.pending.empty() and _nearby_suffix(item, following)
                              and _expects_continuation(value)):
                            # One adjacent pair at most. Each original fragment
                            # gets its ordinary STT, with one decision and reply.
                            deferred = (following, item, value, addressee)
                            continue
                    with self.buffers_lock:
                        if (not self.consent_confirmed or (self._playback_active and not self._open_voice)
                                or item.generation != self.generation or item.session_id != self.session_id
                                or (not during_playback and item.audio_epoch != self._audio_epoch)):
                            continue
                        decision = self._decider.decide(
                            item.session_id, item.user_id, value, authorized=True,
                            consent_confirmed=True, participant_count=participant_count,
                            direct_address=addressee == "jade", other_address=addressee == "other")
                    if not decision.should_reply:
                        if decision.reason == 'muted':
                            self._stop_playback(self.connection)
                            for _, work in self._submitted:
                                self.runtime.cancel_work(work)
                            self._submitted.clear()
                            with self.buffers_lock:
                                self._turn_ids.clear()
                        continue
                    # Scope SQLite uniqueness and associative recall across
                    # restarts. A local counter reused IDs after every launch.
                    message_id = "discord-voice-v2-" + secrets.token_hex(16)
                    with self.buffers_lock:
                        if (not self.consent_confirmed or (self._playback_active and not self._open_voice)
                                or item.generation != self.generation or item.session_id != self.session_id
                                or item.audio_epoch != self._audio_epoch):
                            continue
                        if len(self._turn_ids) >= 8:
                            self._turn_ids.pop(next(iter(self._turn_ids)))
                        self._turn_ids[message_id] = (item.session_id, item.user_id, decision.turn_id)
                    incoming = Incoming(
                        "discord_voice", item.author, value,
                        channel=str(self.channel_id),
                        message_id=message_id, force_reply=True,
                        speaker_id=item.user_id, voice_session_id=item.session_id,
                        conversation_id=(self.voice_conversation_id(
                            item.user_id, item.session_id) or ""))
                    live_adapter = getattr(self, "live", None)
                    if live_adapter is not None and await live_adapter.handle_turn(
                            incoming, item.pcm,
                            valid=lambda: self._capture_authorized(
                                item.user_id, item.generation, item.session_id, item.audio_epoch)):
                        continue
                    await self.submit_admitted_turn(incoming, generation=item.generation)
            except asyncio.CancelledError:
                raise
            except Exception:
                import logging
                logging.getLogger("jade.discord.voice").warning(
                    "Discord voice chunk dropped after STT or delivery failure")
            finally:
                # The worker may sleep on get() for hours. Only an immediately
                # following fragment should keep its predecessor alive.
                item = following = preceding = initial = prefix = value = incoming = None
                self.pending.task_done()

    async def submit_admitted_turn(self, incoming, *, generation):
        """Submit one already admitted turn, retaining transport cancellation."""
        if not self._allowed(incoming.speaker_id, generation, incoming.voice_session_id):
            return
        if self._classic_busy():
            return
        try:
            work = await self.runtime.submit(incoming)
        except BusyTurn:
            return
        if isinstance(work, Work):
            if self._classic_busy():
                with self.buffers_lock:
                    self._classic_discarding = False
                    self._discard_classic_capture_locked()
                # Drop pending audio of the gap immediately, without STT.
                while not self.pending.empty():
                    pending = self.pending.get_nowait()
                    self.pending.task_done()
                    if pending is None:
                        self.pending.put_nowait(None)
                        break
            self._submitted = [(old_generation, previous) for old_generation, previous in self._submitted
                               if not previous.cancelled and (previous.task is None or not previous.task.done())]
            self._submitted.append((generation, work))
            if not self._allowed(incoming.speaker_id, generation, incoming.voice_session_id):
                self.runtime.cancel_work(work)

    async def connect(self, client):
        async with self.lifecycle_lock:
            await self._connect_locked(client)

    async def _connect_locked(self, client):
        if self.connection is not None:
            return
        with self.buffers_lock:
            if not self.consent_confirmed or not self.authorized_user_ids or not self.session_id:
                raise ValueError("Discord voice requires explicit consent and authorized users")
            own_bot_id = getattr(getattr(client, "user", None), "id", None)
            if type(own_bot_id) is not int or own_bot_id <= 0:
                raise ValueError("Discord bot identity is not available")
            generation = self.generation
            self.own_bot_id = own_bot_id
        try:
            from discord.ext import voice_recv
        except ImportError as exc:
            raise RuntimeError("install optional discord-voice extra") from exc
        channel = client.get_channel(self.channel_id)
        if channel is None or not hasattr(channel, "connect"):
            raise ValueError("configured Discord voice channel not available")
        with self.buffers_lock:
            allowed, own_bot_id = self.authorized_user_ids, self.own_bot_id
        participants = self._snapshot_humans(channel, allowed, own_bot_id)
        if participants is None:
            raise ValueError("Discord voice participants are not authorized")
        with self.buffers_lock:
            if self.generation != generation or not self.consent_confirmed:
                raise ValueError("Discord voice authorization changed during connection")
            self._participants = participants
        connection = await channel.connect(cls=voice_recv.VoiceRecvClient)
        with self.buffers_lock:
            valid = (self.generation == generation and self.consent_confirmed
                     and bool(self.authorized_user_ids) and self.session_id is not None)
        if (not valid or self._snapshot_humans(channel, allowed, own_bot_id) != participants):
            await asyncio.wait_for(connection.disconnect(), timeout=2)
            raise ValueError("Discord voice authorization changed during connection")
        self.loop = asyncio.get_running_loop()
        bridge = self

        class Sink(voice_recv.AudioSink):
            def wants_opus(self):
                return False
            def write(self, user, data):
                if user is None or getattr(user, "bot", None) is not False:
                    return
                pcm = getattr(data, "pcm", None)
                if pcm:
                    bridge.receive_pcm(
                        user.id, getattr(user, "display_name", str(user)), bytes(pcm))
            def cleanup(self):
                pass

        try:
            self.worker = asyncio.create_task(self._consume(), name="jade-discord-voice")
            self._poller = asyncio.create_task(self._poll_turns(), name="jade-discord-turn-poll")
            self.connection = connection
            connection.listen(Sink())
        except BaseException:
            await self._close_locked()
            raise

    def reply_authorized(self, source):
        """Check the source and current session before any reply side effect."""
        speaker_id = getattr(source, "speaker_id", None)
        session_id = getattr(source, "voice_session_id", "")
        if (getattr(source, "platform", None) != "discord_voice"
                or getattr(source, "channel", None) != str(self.channel_id)
                or type(speaker_id) is not int or speaker_id <= 0 or not session_id):
            return False
        with self.buffers_lock:
            connection, generation = self.connection, self.generation
            if (connection is None or self.session_id != session_id
                    or speaker_id not in self.authorized_user_ids
                    or (self._participants is not None and speaker_id not in self._participants)):
                return False
        if not self._playback_authorized(connection, generation, session_id):
            return False
        with self.buffers_lock:
            return (self.generation == generation and self.session_id == session_id
                    and self._participants is not None and speaker_id in self._participants)

    async def play_for_reply(self, wav: bytes, source):
        """Play only a reply from an authorized speaker in the active session."""
        speaker_id = getattr(source, "speaker_id", None)
        session_id = getattr(source, "voice_session_id", "")
        if not self.reply_authorized(source):
            raise PermissionError("Discord voice reply source is not authorized")
        return await self.play(wav, expected_session=session_id, expected_speaker=speaker_id)

    async def play_pcm_stream_for_reply(self, chunks, source, *, max_input_bytes=MAX_PLAYBACK_PCM_BYTES,
                                        live_session=None):
        """Session-bound progressive audio; no second OpenAI request."""
        if not self.reply_authorized(source):
            raise PermissionError("Discord voice reply source is not authorized")
        return await self.play_pcm_stream(
            chunks, expected_session=source.voice_session_id,
            expected_speaker=source.speaker_id, max_input_bytes=max_input_bytes,
            live_session=live_session)

    def mark_dialogue_played(self, source, cue):
        return self.mark_voice_reply_played(source, cue=cue)

    def mark_voice_reply_played(self, source, *, cue=""):
        """Acknowledge a successfully played reply in its still-valid session."""
        if not self.reply_authorized(source):
            return False
        with self.buffers_lock:
            entry = self._turn_ids.pop(getattr(source, 'message_id', ''), None)
            if (entry is None or entry[0] != self.session_id
                    or entry[0] != getattr(source, 'voice_session_id', None)
                    or entry[1] != getattr(source, 'speaker_id', None)):
                return False
            recorded = self._decider.mark_replied(entry[0], entry[2], cue=cue)
        # A transport observation happens only after the existing voice
        # acknowledgment succeeds. It never changes its return value.
        if recorded:
            observe_delivery("playback_completed", "discord_voice",
                             proof="discord_audio_consumer")
        return recorded

    def _begin_playback(self, connection, generation, session_id):
        """Invalidate buffered input before starting a half-duplex response."""
        with self.buffers_lock:
            if (not self.consent_confirmed or self.generation != generation
                    or self.session_id != session_id or self.connection is not connection):
                raise PermissionError("Discord voice playback authorization is no longer valid")
            if self._playback_active:
                raise RuntimeError("Discord voice playback already active")
            self._playback_active = True
            self._audio_epoch += 1
            self.buffers.clear()
            self.buffer_updated.clear()
            if self._open_voice:
                # Mark any overlapping turn for discard, even if STT finishes
                # after playback or another streaming phrase starts.
                self._playback_turns.update(int(uid) for uid in self._segmenter.active_users)
                self._playback_turns.update(self._assemblies)
            else:
                self._segmenter.revoke()
                self._assemblies.clear()
                self._discard_turns.clear()
                self._authors.clear()
        if self._transcribing is not None:
            if self._open_voice:
                self._transcribing_during_playback = True
            else:
                self._transcribing.cancel()
        pending_interruptions = []
        while True:
            try:
                pending = self.pending.get_nowait()
            except asyncio.QueueEmpty:
                break
            else:
                self.pending.task_done()
                if (self._open_voice and isinstance(pending, _VoiceChunk)
                        and pending.generation == generation
                        and pending.session_id == session_id):
                    pending_interruptions.append(replace(pending, during_playback=True))
        for pending in pending_interruptions:
            self.pending.put_nowait(pending)

    def _end_playback(self):
        with self.buffers_lock:
            self._audio_epoch += 1
            self._playback_active = False
            if not self._open_voice:
                self._segmenter.revoke()
                self._assemblies.clear()
                self._discard_turns.clear()
                self._authors.clear()

    def _notify_playback(self, observer, event, wav):
        if observer is not None:
            try:
                observer(event, wav)
            except Exception:
                import logging
                logging.getLogger("jade.discord.voice").warning("Playback observer failed")

    def _voice_output_available(self, live_session=None):
        live = getattr(self, "live", None)
        return live.playback_allowed(live_session) if live is not None else live_session is None

    async def play_pcm_stream(self, chunks, *, expected_session=None, expected_speaker=None,
                              max_input_bytes=MAX_PLAYBACK_PCM_BYTES, live_session=None, observer=None):
        """Play 24 kHz mono PCM incrementally as 20 ms Discord PCM frames.

        Transport snapshots, mute and generation checks remain authoritative.
        No WAV temp file, FFmpeg process or duplicate TTS invocation. A stream
        error after first playback stops the voice, never replays a full answer.
        """
        connection = self.connection
        if connection is None:
            return False
        with self.buffers_lock:
            generation, session_id = self.generation, self.session_id
            if (expected_session is not None and
                    (session_id != expected_session
                     or not self._playback_speaker_valid_locked(expected_speaker))):
                raise PermissionError("Discord voice reply is from another session")
        await self._require_playback_authorization(connection, generation, session_id)
        if not self._voice_output_available(live_session) or connection.is_playing():
            return False
        self._begin_playback(connection, generation, session_id)
        self.last_pcm_metrics = None
        observer = self.playback_observer if observer is None else observer
        loop = asyncio.get_running_loop()
        # The Discord reader thread does not inherit Runtime's turn context.
        # Deliver frame observations on the event loop with this exact turn.
        observer_context = copy_context()
        done = asyncio.Event()
        failure = []
        source = None
        iterator = None
        started = False

        def notify_frame(level):
            if started and not done.is_set():
                self._notify_playback(observer, "pcm_level", level)

        def observed_frame(frame):
            # The audio thread reports actual consumed frames, not future TTS.
            samples = struct.iter_unpack("<h", frame)
            power = sum(value * value for (value,) in samples) / (len(frame) // 2)
            level = min(1.0, (power ** 0.5) / 10000.0)
            try:
                loop.call_soon_threadsafe(notify_frame, level, context=observer_context.copy())
            except RuntimeError:
                pass

        buffer = DiscordPCMBuffer(on_frame=observed_frame, prebuffer_frames=5,
                                  max_input_bytes=max_input_bytes,
                                  live_audio=live_session is not None,
                                  voice_gain=3.0 if live_session is not None else 2.0)
        timing = PCMProgressTiming()
        timing_token = active_pcm_timing.set(timing)
        playback_completed = False
        def after(err):
            if err is not None:
                failure.append(True)  # Do not log Discord's exception text.
            buffer.abort()
            try:
                loop.call_soon_threadsafe(done.set)
            except RuntimeError:
                pass

        try:
            source = make_discord_source(buffer)
            await self._require_playback_authorization(connection, generation, session_id)
            connection.play(source, after=after)
            started = True
            self._notify_playback(observer, "pcm_start", None)
            iterator = chunks.__aiter__()
            while True:
                pending = asyncio.create_task(iterator.__anext__())
                try:
                    while not pending.done():
                        if done.is_set() or buffer.aborted:
                            raise RuntimeError("Discord PCM playback ended before TTS")
                        await self._require_playback_authorization(
                            connection, generation, session_id)
                        await asyncio.wait({pending}, timeout=0.05)
                    try:
                        chunk = pending.result()
                    except StopAsyncIteration:
                        break
                finally:
                    if not pending.done():
                        pending.cancel()
                    await asyncio.gather(pending, return_exceptions=True)
                if done.is_set() or buffer.aborted:
                    raise RuntimeError("Discord PCM playback ended before TTS")
                await self._require_playback_authorization(connection, generation, session_id)
                await buffer.feed(chunk)
            await buffer.finish()
            # Only the last queued frames remain here, even for long Live sessions.
            await asyncio.wait_for(done.wait(), timeout=PCM_DRAIN_SECONDS)
            if failure:
                raise RuntimeError("Discord PCM playback failed")
            await self._require_playback_authorization(connection, generation, session_id)
            playback_completed = True
            return True
        finally:
            buffer.abort()
            try:
                timing.log(buffer.first_nonzero_read_at, playback_completed=playback_completed)
            finally:
                active_pcm_timing.reset(timing_token)
            # Never attribute metrics from a revoked channel/session to its
            # replacement. No text or PCM is retained in these counters.
            with self.buffers_lock:
                if (self.connection is connection and self.generation == generation
                        and self.session_id == session_id):
                    self.last_pcm_metrics = buffer.metrics()
            try:
                if iterator is not None:
                    close = getattr(iterator, "aclose", None)
                    if callable(close):
                        await close()
            finally:
                try:
                    if started:
                        started = False
                        self._notify_playback(observer, "pcm_end", None)
                    if source is not None:
                        try:
                            self._stop_playback(connection)
                        finally:
                            source.cleanup()
                finally:
                    # Always clear playback state, even if stream finalization
                    # or Discord's own cleanup raises during cancellation.
                    self._end_playback()

    async def play(self, wav: bytes, *, expected_session=None, expected_speaker=None, observer=None):
        """Optional playback of OpenAI-generated WAV, never a TTS engine."""
        connection = self.connection
        if connection is None:
            return False
        with self.buffers_lock:
            generation, session_id = self.generation, self.session_id
            if (expected_session is not None and
                    (session_id != expected_session or not self._playback_speaker_valid_locked(expected_speaker))):
                raise PermissionError("Discord voice reply is from another session")
        await self._require_playback_authorization(connection, generation, session_id)
        if not self._voice_output_available():
            return False
        self._begin_playback(connection, generation, session_id)
        path = None
        source = None
        observer = self.playback_observer if observer is None else observer
        started = False
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as fp:
                fp.write(boost_wav(wav))
                path = Path(fp.name)
            if connection.is_playing():
                # Caller serializes Jade voice; refuse overlapping attempts.
                return False
            source = _ffmpeg_source(path)
            done = asyncio.Event()
            failure = []
            loop = asyncio.get_running_loop()
            def after(err):
                if err is not None:
                    failure.append(err)
                loop.call_soon_threadsafe(done.set)
            await self._require_playback_authorization(connection, generation, session_id)
            connection.play(
                source, after=after)
            started = True
            self._notify_playback(observer, "start", wav)
            await asyncio.wait_for(done.wait(), timeout=PLAYBACK_TIMEOUT_SECONDS)
            if failure:
                raise RuntimeError("Discord audio playback failed")
            await self._require_playback_authorization(connection, generation, session_id)
            return True
        finally:
            if started:
                self._notify_playback(observer, "end", wav)
            try:
                if source is not None:
                    try:
                        self._stop_playback(connection)
                    finally:
                        source.cleanup()
            finally:
                try:
                    if path is not None:
                        path.unlink(missing_ok=True)
                finally:
                    self._end_playback()

    async def close(self):
        async with self.lifecycle_lock:
            await self._close_locked()

    async def _close_locked(self):
        poller, self._poller = self._poller, None
        worker, self.worker = self.worker, None
        with self.buffers_lock:
            connection, self.connection = self.connection, None
            self.last_pcm_metrics = None
            if self.session_id:
                self._decider.revoke(self.session_id)
            self._clear_turns_locked()
            self.generation += 1
            self.loop = None
            self.authorized_user_ids = frozenset()
            self.consent_confirmed = False
            self.session_id = None
            self.own_bot_id = None
            self._participants = None
        if connection is not None:
            self._stop_playback(connection)
            try:
                connection.stop_listening()
            except Exception:
                import logging
                logging.getLogger("jade.discord.voice").warning("Discord listener cleanup failed")
        for _, work in self._submitted:
            self.runtime.cancel_work(work)
        self._submitted.clear()
        if worker is not None:
            worker.cancel()
        if poller is not None:
            poller.cancel()
            await asyncio.gather(poller, return_exceptions=True)
        if worker is not None:
            try:
                await asyncio.wait_for(asyncio.gather(worker, return_exceptions=True), timeout=2)
            except TimeoutError:
                pass
        while True:
            try:
                self.pending.get_nowait()
            except asyncio.QueueEmpty:
                break
            else:
                self.pending.task_done()
        with self.buffers_lock:
            self.buffers.clear()
            self.buffer_updated.clear()
        if connection is not None:
            await asyncio.wait_for(connection.disconnect(), timeout=2)


class OpenVoiceBridge(DiscordVoiceBridge):
    """Voice bridge with no participant or channel access filtering.

    Discord itself selects the initial channel; the same connection can be
    moved to another one. Every voice source is processed except Jade itself.
    A random session ID isolates replies when the connection/channel changes.
    The base bridge is kept for older callers, but this mode never requests or
    checks a participant allowlist or consent confirmation.
    """

    _open_voice = True

    def __init__(self, services, runtime, channel_id, *, threshold=550,
                 group_reply_rate=0.20, activity_detector=None):
        super().__init__(services, runtime, channel_id, threshold=threshold,
                         activity_detector=activity_detector)
        self._decider = ConversationTurnDecider(group_reply_probability=group_reply_rate)
        self._awaiting_channel_update = False
        self.live = None
        self._stream_transition = False
        self.stream_capture_epoch = 0

    def hot_settings(self):
        from .runtime_actions import HotSetting
        return (HotSetting("discord.voice.group_reply_probability", 0, 1,
                           lambda: self._decider.group_reply_probability,
                           lambda value: setattr(self._decider, "group_reply_probability", value)),)

    def active_stream_binding(self):
        # Some offline/legacy callers use a minimal Runtime double.
        if not callable(getattr(type(self.runtime), "activate_stream", None)):
            return None
        return self.runtime.stream_sessions.binding

    def stream_blocks_live(self):
        return self._stream_transition or self.active_stream_binding() is not None

    def set_stream_transition(self, enabled):
        # Publish the gate to the Discord receiver before any async close.
        with self.buffers_lock:
            self._stream_transition = bool(enabled)
            self.stream_capture_epoch += 1

    def stream_voice_pending(self):
        with self.buffers_lock:
            return bool(self._segmenter.active_users or self._assemblies or self._scheduled
                        or self.pending._unfinished_tasks or self._transcribing is not None
                        or self._playback_active)

    def stream_owner_candidate(self, context):
        if not self.delivery_context_valid(context):
            return None
        members = getattr(getattr(context.connection, "channel", None), "members", None)
        if not isinstance(members, (list, tuple)):
            return None
        humans = [member.id for member in members
                  if getattr(member, "bot", None) is False
                  and type(getattr(member, "id", None)) is int and member.id > 0]
        # Only the owner may be captured for a potentially public broadcast.
        if len(humans) != 1 or any(getattr(member, "bot", None) is not True
                and getattr(member, "bot", None) is not False for member in members):
            return None
        return humans[0]

    def discard_stream_capture(self):
        with self.buffers_lock:
            self._audio_epoch += 1
            self._clear_turns_locked()
        if self._transcribing is not None:
            self._transcribing.cancel()
        while not self.pending.empty():
            item = self.pending.get_nowait()
            self.pending.task_done()
            if item is None:
                self.pending.put_nowait(None)
                break

    def receive_pcm(self, user_id, author, pcm):
        # Capture the routing generation before deciding which engine owns
        # this frame. Never reinterpret an old frame after an OFF/ON cycle.
        with self.buffers_lock:
            if self._stream_transition:
                return
            epoch = self.stream_capture_epoch
            binding = self.active_stream_binding()
            if binding is not None and (self.runtime.stream_sessions.suspended(binding)
                    or user_id != binding.owner_speaker or str(self.channel_id) != binding.discord_channel
                    or self.session_id != binding.voice_session):
                return
        if binding is None and self.live is not None and self.live.offer_pcm(user_id, author, pcm):
            return
        return super().receive_pcm(user_id, author, pcm, stream_epoch=epoch)

    def receive_classic_pcm(self, user_id, author, pcm):
        """Resume a captured turn only when Live provably never started."""
        with self.buffers_lock:
            if self._stream_transition or self.active_stream_binding() is not None:
                return
            epoch = self.stream_capture_epoch
        for offset in range(0, len(pcm), PCM_CHUNK_BYTES):
            super().receive_pcm(user_id, author, pcm[offset:offset + PCM_CHUNK_BYTES],
                                stream_epoch=epoch)

    async def _close_locked(self):
        try:
            if self.live is not None:
                await self.live.close()
        finally:
            # Discord's connector bounds shutdown. Cancellation of a slow Live
            # close cannot skip revocation/disconnection of its voice transport.
            await super()._close_locked()

    def _speaker_allowed_locked(self, user_id):
        # This is only the self-echo guard, not a filter on other bot accounts.
        if self._stream_transition:
            return False
        binding = self.active_stream_binding()
        if binding is not None and (self.runtime.stream_sessions.suspended(binding)
                or user_id != binding.owner_speaker or str(self.channel_id) != binding.discord_channel
                or self.session_id != binding.voice_session):
            return False
        return (type(user_id) is int and user_id > 0 and type(self.own_bot_id) is int
                and user_id != self.own_bot_id)

    def _playback_speaker_valid_locked(self, user_id):
        # None denotes a reply originating outside the Discord voice input.
        return user_id is None or self._speaker_allowed_locked(user_id)

    def voice_muted(self):
        with self.buffers_lock:
            return self._decider.is_muted(self.session_id)

    def delivery_context(self):
        """Bind an output to this connection; None means no active destination."""
        with self.buffers_lock:
            if not self.consent_confirmed or self.connection is None or not self.session_id:
                return None
            context = _DeliveryContext(self.generation, self.session_id,
                                       self.channel_id, self.connection)
        return context if self.delivery_context_valid(context) else None

    def delivery_context_valid(self, context):
        if not isinstance(context, _DeliveryContext):
            return False
        if not self._playback_authorized(context.connection, context.generation, context.session_id):
            return False
        with self.buffers_lock:
            return (self.connection is context.connection and self.channel_id == context.channel_id
                    and self.generation == context.generation and self.session_id == context.session_id)

    async def play_for_context(self, wav, context, *, observer=None):
        if not self.delivery_context_valid(context):
            raise PermissionError("Discord voice destination changed")
        options = {} if observer is None else {"observer": observer}
        return await self.play(wav, expected_session=context.session_id, **options)

    async def play_pcm_stream_for_context(self, chunks, context, *, observer=None):
        if not self.delivery_context_valid(context):
            raise PermissionError("Discord voice destination changed")
        options = {} if observer is None else {"observer": observer}
        return await self.play_pcm_stream(chunks, expected_session=context.session_id, **options)

    async def _connect_locked(self, client):
        if self.connection is not None:
            with self.buffers_lock:
                active = self.consent_confirmed and self.session_id is not None
            if active:
                return
            await self._close_locked()
        own_bot_id = getattr(getattr(client, "user", None), "id", None)
        if type(own_bot_id) is not int or own_bot_id <= 0:
            raise ValueError("Discord bot identity is not available")
        try:
            from discord.ext import voice_recv
            from .discord_dave import DaveVoiceRecvClient
        except ImportError as exc:
            raise RuntimeError("install optional discord-voice extra") from exc
        channel = client.get_channel(self.channel_id)
        if channel is None or not hasattr(channel, "connect"):
            raise ValueError("Discord voice channel is not available")
        with self.buffers_lock:
            connecting_generation = self.generation
        try:
            connection = await channel.connect(cls=DaveVoiceRecvClient)
        except asyncio.CancelledError:
            # discord.py caches the protocol before the handshake. A cancelled
            # connect only soft-disconnects, so explicit cleanup frees that slot.
            pending = getattr(getattr(channel, "guild", None), "voice_client", None)
            if isinstance(pending, DaveVoiceRecvClient):
                try:
                    await asyncio.wait_for(pending.disconnect(force=True), timeout=2)
                except Exception:
                    import logging
                    logging.getLogger("jade.discord.voice").warning("Pending voice connection cleanup failed")
            raise
        loop = asyncio.get_running_loop()
        with self.buffers_lock:
            stale = self.generation != connecting_generation or self.connection is not None
            if not stale:
                self.generation += 1
                self.session_id = secrets.token_hex(16)
                self.own_bot_id = own_bot_id
                self.connection = connection
                self.loop = loop
                # Legacy internal lifecycle flag: not a participant confirmation.
                self.consent_confirmed = True
                self._participants = None
                self._awaiting_channel_update = False
        if stale:
            await asyncio.wait_for(connection.disconnect(), timeout=2)
            raise RuntimeError("Discord voice connection changed during startup")
        bridge = self

        class Sink(voice_recv.AudioSink):
            def wants_opus(self):
                return False
            def write(self, user, data):
                uid = getattr(user, "id", None)
                if type(uid) is not int or uid <= 0 or uid == bridge.own_bot_id:
                    return
                pcm = getattr(data, "pcm", None)
                if pcm:
                    bridge.receive_pcm(uid, getattr(user, "display_name", str(user)), bytes(pcm))
            def cleanup(self):
                pass

        try:
            self.worker = asyncio.create_task(self._consume(), name="jade-discord-voice")
            self._poller = asyncio.create_task(self._poll_turns(), name="jade-discord-turn-poll")
            connection.listen(Sink())
            if self.live is not None:
                await self.live.start()
        except BaseException:
            await self._close_locked()
            raise

    def _rotate_transport(self, channel_id, expected, *, awaiting=False):
        """Invalidate old replies on a move while retaining the same connection."""
        with self.buffers_lock:
            if ((self.generation, self.session_id) != expected or self.connection is None
                    or not self.consent_confirmed):
                return False
            if self.session_id:
                self._decider.revoke(self.session_id)
            self._clear_turns_locked()
            self.generation += 1
            self.last_pcm_metrics = None  # Never carry channel metrics into the new session.
            generation = self.generation
            self.session_id = secrets.token_hex(16)
            self.channel_id = channel_id
            self._awaiting_channel_update = awaiting
            self.buffers.clear()
            self.buffer_updated.clear()
            loop, connection = self.loop, self.connection
        if loop is not None:
            try:
                if asyncio.get_running_loop() is loop:
                    self._stop_playback(connection)
                else:
                    loop.call_soon_threadsafe(self._stop_playback, connection)
            except RuntimeError:
                try:
                    loop.call_soon_threadsafe(self._stop_playback, connection)
                except RuntimeError:
                    pass
            try:
                loop.call_soon_threadsafe(self._purge_stale, generation)
            except RuntimeError:
                pass
        if self.live is not None:
            self.live.notify_transport_changed()
        return True

    def _transport_current(self, connection, expected):
        """Follow the active connection; this never decides who may join."""
        channel_id = getattr(getattr(connection, "channel", None), "id", None)
        if type(channel_id) is not int or channel_id <= 0:
            return False
        with self.buffers_lock:
            if (self.generation, self.session_id) != expected or self.connection is not connection:
                return False
            old_channel = self.channel_id
            awaiting = self._awaiting_channel_update
            if awaiting and channel_id == old_channel:
                self._awaiting_channel_update = False
                awaiting = False
        if awaiting:
            return False  # Discord has not yet reflected its own move event.
        if channel_id != old_channel:
            self._rotate_transport(channel_id, expected)
            return False  # Discard work from the previous connection channel.
        return True

    def _capture_authorized(self, user_id, generation=None, session_id=None, audio_epoch=None):
        with self.buffers_lock:
            if (not self.consent_confirmed or (self._playback_active and not self._open_voice)
                    or (generation is not None and generation != self.generation)
                    or (session_id is not None and session_id != self.session_id)
                    or (audio_epoch is not None and audio_epoch != self._audio_epoch)
                    or not self._speaker_allowed_locked(user_id)):
                return False
            expected = (self.generation, self.session_id)
            connection = self.connection
        if connection is None or not self._transport_current(connection, expected):
            return False
        with self.buffers_lock:
            return (self.consent_confirmed
                    and (self.generation, self.session_id) == expected
                    and self.connection is connection
                    and (audio_epoch is None or audio_epoch == self._audio_epoch)
                    and self._speaker_allowed_locked(user_id))

    def _playback_authorized(self, connection, generation, session_id):
        expected = (generation, session_id)
        if not self._transport_current(connection, expected):
            return False
        with self.buffers_lock:
            return (self.consent_confirmed and (self.generation, self.session_id) == expected
                    and self.connection is connection and not self._decider.is_muted(session_id))

    async def _require_playback_authorization(self, connection, generation, session_id):
        # A muted session remains connected to hear the resume command.
        if not self._playback_authorized(connection, generation, session_id):
            raise PermissionError("Discord voice destination unavailable")

    def reply_authorized(self, source):
        speaker_id = getattr(source, "speaker_id", None)
        session_id = getattr(source, "voice_session_id", "")
        if (getattr(source, "platform", None) != "discord_voice"
                or type(speaker_id) is not int or speaker_id <= 0 or not session_id):
            return False
        with self.buffers_lock:
            connection, generation = self.connection, self.generation
            if (connection is None or self.session_id != session_id
                    or not self._speaker_allowed_locked(speaker_id)):
                return False
        if getattr(source, "system_initiative", False):
            members = getattr(getattr(connection, "channel", None), "members", None)
            if not isinstance(members, (list, tuple)) or not any(
                    type(getattr(person, "id", None)) is int
                    and person.id == speaker_id and getattr(person, "bot", True) is False
                    for person in members):
                return False  # Never speak if the joining human already left.
        if not self._playback_authorized(connection, generation, session_id):
            return False
        with self.buffers_lock:
            return (self.generation == generation and self.session_id == session_id
                    and self.connection is connection
                    and getattr(source, "channel", None) == str(self.channel_id))

    async def voice_state_changed(self, member, before, after, *, own_bot_id=None):
        before_id = getattr(getattr(before, "channel", None), "id", None)
        after_id = getattr(getattr(after, "channel", None), "id", None)
        speaker = getattr(member, "id", None)
        if (before_id == after_id == self.channel_id and type(speaker) is int
                and speaker != own_bot_id and getattr(after, "self_mute", None) is True
                and getattr(before, "self_mute", None) is False):
            with self.buffers_lock:
                turns = self._segmenter.finish_speaker(str(speaker))
                ready = self._collect_turns_locked(turns, time.monotonic())
                self._authors.pop(speaker, None)
                self._playback_turns.discard(speaker)
            for item in ready:
                self._accept(item)
            return
        binding = self.active_stream_binding()
        if (binding is not None and before_id != after_id
                and binding.discord_channel in (str(before_id), str(after_id))):
            self.runtime.stream_sessions.invalidate(binding)
            self.discard_stream_capture()
        if (self.live is not None and before_id != after_id
                and self.channel_id in (before_id, after_id)):
            await self.live.transport_changed()
        if getattr(member, "id", None) != own_bot_id:
            return  # Other users and bots require no validation or reauthorization.
        if before_id == after_id:
            return
        with self.buffers_lock:
            expected = (self.generation, self.session_id)
            connection = self.connection
            channel_id = self.channel_id
        if connection is None:
            return
        if after_id is None:
            if self.set_session([], consent_confirmed=False, _expected=expected):
                await self._close_if_revoked(expected[0] + 1)
        elif type(after_id) is int and after_id > 0 and after_id != channel_id:
            current = getattr(getattr(connection, "channel", None), "id", None)
            self._rotate_transport(after_id, expected, awaiting=current != after_id)
