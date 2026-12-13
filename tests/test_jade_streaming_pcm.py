"""Targeted offline regressions for progressive TTS and Discord PCM playback."""
import asyncio
from contextvars import ContextVar
import math
from pathlib import Path
import struct
import tempfile
import types
import unittest
from unittest.mock import AsyncMock, patch

from src.jade_runtime.discord_pcm import DiscordPCMBuffer, FRAME_BYTES
from src.jade_runtime.discord_voice import OpenVoiceBridge
from src.jade_runtime.messages import Incoming, Reply
from src.jade_runtime.output import SpeechOutput
from src.jade_runtime.realtime_tts import RealtimeTTS, RealtimeTTSError, RealtimeConnectionPool
from src.jade_runtime.speech_limits import MAX_PLAYBACK_PCM_BYTES
from tests.test_jade_realtime_tts import (FakeClient, FakeManager, FakeConnection as FakeRealtimeConnection,
                                         configured, created, delta, transcript, done)


class PCMBufferTests(unittest.IsolatedAsyncioTestCase):
    async def test_progressive_frames_maintain_interpolation_across_deltas(self):
        pcm = struct.pack("<" + "h" * 480, *([1000, -1000] * 240))
        buffer = DiscordPCMBuffer()
        self.assertEqual(buffer.read(), b"\x00" * FRAME_BYTES)
        await buffer.feed(pcm[:63])
        await buffer.feed(pcm[63:65])
        await buffer.feed(pcm[65:])
        frame = buffer.read()
        self.assertEqual(len(frame), FRAME_BYTES)
        self.assertEqual(struct.unpack_from("<hhhhhhhh", frame),
                         (1000, 1000, 1000, 1000, 0, 0, -1000, -1000))
        await buffer.finish()
        self.assertEqual(buffer.read(), b"")
        self.assertEqual(len(frame), FRAME_BYTES)

    async def test_temporary_gap_is_silence_but_finish_is_real_eof(self):
        buffer = DiscordPCMBuffer()
        self.assertEqual(buffer.read(), b"\x00" * FRAME_BYTES)
        await buffer.feed(b"\x01\x00" * 100)
        self.assertEqual(buffer.read(), b"\x00" * FRAME_BYTES)
        await buffer.finish()
        self.assertEqual(len(buffer.read()), FRAME_BYTES)
        self.assertEqual(buffer.read(), b"")

    async def test_live_preserves_high_frequencies_across_fragmented_real_time_frames(self):
        # A 6 kHz tone loses about 1.4 dB with the classic linear conversion.
        # Measure that frequency's amplitude independently of the filter delay.
        tone = [round(12000 * math.sin(math.tau * index / 4)) for index in range(480)]
        pcm = struct.pack("<480h", *tone)
        live = DiscordPCMBuffer(live_audio=True)
        unfragmented = DiscordPCMBuffer(live_audio=True)
        for _ in range(3):
            await live.feed(pcm[:63])
            await live.feed(pcm[63:319])
            await live.feed(pcm[319:])
            await unfragmented.feed(pcm)
            frame = live.read()
            self.assertEqual(len(frame), FRAME_BYTES)
            self.assertEqual(frame, unfragmented.read())
            end = tuple(sample for (sample,) in struct.iter_unpack("<h", frame))[64::2]
            sine = sum(value * math.sin(math.tau * index / 8) for index, value in enumerate(end))
            cosine = sum(value * math.cos(math.tau * index / 8) for index, value in enumerate(end))
            gain = 2 * math.hypot(sine, cosine) / (len(end) * 12000)
            self.assertGreater(gain, 0.97)
            self.assertLess(gain, 1.01)
        await live.finish()
        self.assertEqual(live.read(), b"")
        self.assertEqual(live.metrics().underrun_silence_frames, 0)

    async def test_live_interpolation_clamps_full_scale_transients(self):
        live = DiscordPCMBuffer(live_audio=True)
        samples = [-32768] * 240 + [32767] * 240
        await live.feed(struct.pack("<480h", *samples))
        frame = live.read()
        self.assertEqual(len(frame), FRAME_BYTES)
        self.assertIn(-32768, struct.unpack("<1920h", frame))
        self.assertIn(32767, struct.unpack("<1920h", frame))

    async def test_backpressure_bounded_and_abort_unblocks_writer(self):
        buffer = DiscordPCMBuffer(max_frames=5)
        task = asyncio.create_task(buffer.feed(b"\x10\x00" * (480 * 8)))
        await asyncio.sleep(0.03)
        self.assertFalse(task.done())
        buffer.abort()
        with self.assertRaises(RuntimeError):
            await asyncio.wait_for(task, 1)
        self.assertEqual(buffer.read(), b"")

    async def test_metrics_separate_initial_silence_from_live_underruns(self):
        buffer = DiscordPCMBuffer(prebuffer_frames=2)
        self.assertEqual(buffer.read(), b"\x00" * FRAME_BYTES)
        await buffer.feed(b"\x12\x00" * (480 * 2))
        self.assertTrue(any(buffer.read()))
        self.assertTrue(any(buffer.read()))
        self.assertEqual(buffer.read(), b"\x00" * FRAME_BYTES)
        stats = buffer.metrics()
        self.assertEqual(stats.frames_read, 4)
        self.assertEqual(stats.prebuffer_silence_frames, 1)
        self.assertEqual(stats.underrun_silence_frames, 1)
        self.assertEqual(stats.max_queued_frames, 2)
        self.assertIsNotNone(stats.first_nonzero_read_ms)
        self.assertGreaterEqual(stats.first_nonzero_read_ms, 0)
        self.assertNotIn("audio", repr(stats).lower())
        buffer.abort()

    async def test_large_pcm_input_never_buffers_full_expansion(self):
        buffer = DiscordPCMBuffer(max_frames=5)
        task = asyncio.create_task(buffer.feed(b"\x11\x00" * (480 * 200)))
        await asyncio.sleep(0.03)
        self.assertFalse(task.done())
        self.assertLessEqual(len(buffer._tail), FRAME_BYTES)
        self.assertLessEqual(buffer.metrics().max_queued_frames, 5)
        buffer.abort()
        with self.assertRaises(RuntimeError):
            await asyncio.wait_for(task, 1)

    async def test_invalid_pcm_never_becomes_audio(self):
        buffer = DiscordPCMBuffer()
        with self.assertRaises(ValueError):
            await buffer.feed(b"")
        with self.assertRaises(ValueError):
            await buffer.finish()
        await buffer.feed(b"\x00")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            await buffer.finish()

    async def test_live_can_exceed_tts_duration_without_growing_the_buffer(self):
        buffer = DiscordPCMBuffer(max_frames=5, max_input_bytes=48_000 * 139)
        frame = b"\x12\x00" * 480
        # 138 seconds of synthetic audio, drained immediately without waiting
        # for wall clock or retaining a long recording in the test process.
        for index in range(6900):
            await buffer.feed(frame)
            self.assertEqual(len(buffer.read()), FRAME_BYTES)
            if index % 250 == 0:
                await asyncio.sleep(0)
        await buffer.finish()
        self.assertEqual(buffer.read(), b"")
        self.assertEqual(buffer.metrics().frames_read, 6900)
        self.assertLessEqual(buffer.metrics().max_queued_frames, 5)
        self.assertLessEqual(len(buffer._tail), FRAME_BYTES)

    async def test_classic_tts_allows_135_seconds_and_two_seconds_of_dsp_tail(self):
        synthesis = RealtimeTTS(FakeClient([]))
        self.assertEqual(synthesis.max_audio_bytes, 135 * 48_000)
        self.assertEqual(MAX_PLAYBACK_PCM_BYTES, synthesis.max_audio_bytes + 2 * 48_000)
        self.assertLess(MAX_PLAYBACK_PCM_BYTES + 4096, 7_000_000)
        buffer = DiscordPCMBuffer()
        frame = b"\x01\x00" * 480
        buffer._received = MAX_PLAYBACK_PCM_BYTES - len(frame)
        await buffer.feed(frame)
        self.assertEqual(len(buffer.read()), FRAME_BYTES)
        with self.assertRaisesRegex(ValueError, "limit"):
            await buffer.feed(b"\x01\x00")


class TTSStreamTests(unittest.IsolatedAsyncioTestCase):
    async def test_audio_is_available_before_terminal_response(self):
        waiting = asyncio.Event()
        release = asyncio.Event()
        client = FakeClient([configured(), created(), delta(b"\x04\x00" * 20),
                             transcript(), done()])
        original = client.connection.recv
        calls = 0

        async def recv():
            nonlocal calls
            calls += 1
            if calls == 4:
                waiting.set()
                await release.wait()
            return await original()

        client.connection.recv = recv
        stream = RealtimeTTS(client, verify_transcript=False).stream_pcm("Bonjour Jade.")
        first = await asyncio.wait_for(anext(stream), 1)
        self.assertEqual(first, b"\x04\x00" * 20)
        await asyncio.wait_for(waiting.wait(), 1)
        self.assertFalse(client.manager.closed)
        release.set()
        with self.assertRaises(StopAsyncIteration):
            await asyncio.wait_for(anext(stream), 1)
        self.assertTrue(client.manager.closed)
        self.assertEqual(len(client.calls), 1)
        client.connection.response.cancel.assert_not_awaited()

    async def test_closing_stream_cancels_provider_without_replay(self):
        client = FakeClient([configured(), created(), delta(b"\x01\x00" * 20)])
        stream = RealtimeTTS(client, verify_transcript=False).stream_pcm("Bonjour Jade.")
        self.assertEqual(len(await asyncio.wait_for(anext(stream), 1)), 40)
        await asyncio.wait_for(stream.aclose(), 1)
        self.assertTrue(client.manager.closed)
        client.connection.response.cancel.assert_awaited_once_with(response_id="response-1")

    async def test_failure_after_emission_propagates_with_no_second_request(self):
        client = FakeClient([configured(), created(), delta(b"\x01\x00" * 20),
                             {"type": "error", "error": {"message": "private"}}])
        stream = RealtimeTTS(client, verify_transcript=False).stream_pcm("Bonjour Jade.")
        self.assertTrue(await asyncio.wait_for(anext(stream), 1))
        with self.assertRaises(RealtimeTTSError) as caught:
            await asyncio.wait_for(anext(stream), 1)
        self.assertNotIn("private", str(caught.exception))
        self.assertEqual(len(client.calls), 1)


class RealtimePoolTests(unittest.IsolatedAsyncioTestCase):
    async def test_successful_turns_reuse_socket_without_repeating_requests(self):
        client = FakeClient([configured(), created(), delta(), transcript(), done(),
                             configured(), created(), delta(), transcript(), done()])
        pool = RealtimeConnectionPool(client)
        adapter = RealtimeTTS(client, connection_pool=pool)
        first = await adapter.synthesize("Bonjour Jade.")
        second = await adapter.synthesize("Bonjour Jade.")
        self.assertEqual(first.audio, second.audio)
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(client.connection.response.create.await_count, 2)
        self.assertFalse(client.manager.closed)
        await pool.close()
        self.assertTrue(client.manager.closed)

    async def test_stale_pooled_socket_reconnects_only_before_paid_request(self):
        first = FakeRealtimeConnection([configured(), created(), delta(), transcript(), done()])
        first.session.update = AsyncMock(side_effect=[None, OSError("stale websocket")])
        second = FakeRealtimeConnection([configured(), created(), delta(), transcript(), done()])
        managers = [FakeManager(first), FakeManager(second)]
        client = FakeClient([])
        calls = []
        def connect(**kwargs):
            calls.append(kwargs)
            return managers[len(calls) - 1]
        client.realtime.connect = connect
        pool = RealtimeConnectionPool(client)
        tts = RealtimeTTS(client, connection_pool=pool)
        self.assertTrue((await tts.synthesize("Bonjour Jade.")).audio)
        self.assertTrue((await tts.synthesize("Bonjour Jade.")).audio)
        self.assertEqual(len(calls), 2)
        self.assertEqual(first.response.create.await_count, 1)
        second.response.create.assert_awaited_once()
        self.assertTrue(managers[0].closed)
        await pool.close()
        self.assertTrue(managers[1].closed)

    async def test_failed_turn_drops_pool_and_never_retries(self):
        client = FakeClient([configured(), created(), delta(),
                             {"type": "error", "error": {"message": "private"}}])
        pool = RealtimeConnectionPool(client)
        with self.assertRaises(RealtimeTTSError):
            await RealtimeTTS(client, connection_pool=pool).synthesize("Bonjour Jade.")
        self.assertTrue(client.manager.closed)
        self.assertEqual(len(client.calls), 1)
        await pool.close()


class FakeConnection:
    def __init__(self):
        self.channel = types.SimpleNamespace(id=45)
        self.frames = []
        self.play_task = None
        self.started_audio = asyncio.Event()
        self.threaded = False
        self.stops = 0
        self._playing = False

    def is_playing(self):
        return self._playing

    def play(self, source, *, after):
        self._playing = True

        async def playback():
            try:
                for _ in range(200):
                    # Unlike asyncio.to_thread, run_in_executor does not
                    # propagate the turn context to the audio reader.
                    chunk = (await asyncio.get_running_loop().run_in_executor(None, source.read)
                             if self.threaded else source.read())
                    if not chunk:
                        break
                    self.frames.append(chunk)
                    if any(chunk):
                        self.started_audio.set()
                    await asyncio.sleep(0.001)
                after(None)
            finally:
                self._playing = False

        self.play_task = asyncio.create_task(playback())

    def stop_playing(self):
        self.stops += 1
        if self.play_task is not None and not self.play_task.done():
            self.play_task.cancel()


class StreamBridgeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.discord_mock = patch.dict("sys.modules", {
            "discord": types.SimpleNamespace(AudioSource=object)})
        self.discord_mock.start()
        self.addCleanup(self.discord_mock.stop)
        self.bridge = OpenVoiceBridge(None, None, 45)
        self.connection = FakeConnection()
        self.bridge.connection = self.connection
        self.bridge.consent_confirmed = True
        self.bridge.own_bot_id = 100
        self.bridge.session_id = "a" * 32

    async def test_wav_playback_deadline_covers_full_classic_reply(self):
        self.connection.play = lambda source, after: after(None)
        with patch("src.jade_runtime.discord_voice._ffmpeg_source"), \
                patch("asyncio.wait_for", wraps=asyncio.wait_for) as wait_for:
            self.assertTrue(await self.bridge.play(b"RIFF"))
        self.assertGreater(wait_for.await_args.kwargs["timeout"], 137)

    async def test_reader_starts_before_stream_completion_and_drains(self):
        release = asyncio.Event()
        events = []
        self.bridge.playback_observer = lambda event, value: events.append((event, value))

        async def producer():
            yield b"\x11\x00" * (480 * 5)
            await release.wait()
            yield b"\x22\x00" * 480

        task = asyncio.create_task(self.bridge.play_pcm_stream(producer()))
        await asyncio.wait_for(self.connection.started_audio.wait(), 1)
        self.assertFalse(task.done())
        self.assertTrue(all(len(chunk) == FRAME_BYTES for chunk in self.connection.frames))
        release.set()
        self.assertTrue(await asyncio.wait_for(task, 2))
        self.assertTrue(any(event == "pcm_level" for event, _ in events))
        stats = self.bridge.last_pcm_metrics
        self.assertIsNotNone(stats)
        self.assertIsNotNone(stats.first_nonzero_read_ms)
        self.assertGreater(stats.frames_read, 0)
        self.assertEqual([event for event, _ in events if event in ("pcm_start", "pcm_end")],
                         ["pcm_start", "pcm_end"])
        self.assertGreater(self.connection.stops, 0)

    async def test_bound_observer_receives_threaded_frames_in_its_turn_context(self):
        self.connection.threaded = True
        events = []
        turn = ContextVar("test_turn", default="unbound")
        token = turn.set("stream-turn")
        self.bridge.playback_observer = lambda *_: self.fail("unbound observer invoked")

        async def producer():
            yield b"\x11\x00" * (480 * 8)

        try:
            self.assertTrue(await asyncio.wait_for(self.bridge.play_pcm_stream(
                producer(), observer=lambda event, value: events.append((event, turn.get(), value))), 2))
        finally:
            turn.reset(token)
        self.assertEqual(events[0][:2], ("pcm_start", "stream-turn"))
        self.assertEqual(events[-1][:2], ("pcm_end", "stream-turn"))
        self.assertTrue(any(event == "pcm_level" and value > 0
                            for event, _, value in events))
        self.assertTrue(all(context == "stream-turn" for _, context, _ in events))

    async def test_revoked_session_cannot_publish_stale_pcm_metrics(self):
        release = asyncio.Event()

        async def producer():
            yield b"\x11\x00" * (480 * 5)
            await release.wait()
            yield b"\x22\x00" * 480

        task = asyncio.create_task(self.bridge.play_pcm_stream(producer()))
        await asyncio.wait_for(self.connection.started_audio.wait(), 1)
        with self.bridge.buffers_lock:
            self.bridge.generation += 1
            self.bridge.session_id = "b" * 32
        with self.assertRaises((PermissionError, RuntimeError)):
            await asyncio.wait_for(task, 2)
        self.assertIsNone(self.bridge.last_pcm_metrics)

    async def test_revocation_discards_previous_session_metrics(self):
        self.bridge.last_pcm_metrics = object()
        self.assertTrue(self.bridge.set_session([], consent_confirmed=False))
        self.assertIsNone(self.bridge.last_pcm_metrics)

    async def test_channel_move_discards_previous_session_metrics(self):
        self.bridge.last_pcm_metrics = object()
        expected = (self.bridge.generation, self.bridge.session_id)
        self.assertTrue(self.bridge._rotate_transport(46, expected))
        self.assertIsNone(self.bridge.last_pcm_metrics)

    async def test_provider_error_stops_reader_and_never_replays(self):
        async def producer():
            yield b"\x11\x00" * 480
            raise RealtimeTTSError("synthesis failure")

        with self.assertRaises(RealtimeTTSError):
            await asyncio.wait_for(self.bridge.play_pcm_stream(producer()), 2)
        self.assertGreater(self.connection.stops, 0)
        self.assertFalse(self.bridge._playback_active)


class StreamOutputTests(unittest.IsolatedAsyncioTestCase):
    async def test_voice_reply_uses_stream_once_and_clears_subtitles(self):
        class Services:
            def __init__(self):
                self.synthesized = False
                self.stream_calls = 0
            def stream_speech_pcm(self, text):
                self.stream_calls += 1
                async def iterator():
                    yield b"\x11\x00" * 480
                return iterator()
            async def synthesize_wav(self, text):
                self.synthesized = True
                return b"legacy"
        class Bridge:
            played = False
            def reply_authorized(self, source):
                return True
            async def play_pcm_stream_for_reply(self, stream, source):
                assert await anext(stream)
                self.played = True
                return True
            def mark_voice_reply_played(self, source):
                self.ack = True
        class Silent:
            mode = "none"
            async def play(self, wav):
                raise AssertionError("No local WAV player must run")
        source = Incoming("discord_voice", "A", "bonjour", channel="45",
                          voice_session_id="a" * 32, speaker_id=12, force_reply=True)
        with tempfile.TemporaryDirectory() as directory:
            service = Services()
            bridge = Bridge()
            path = Path(directory) / "subtitle.txt"
            output = SpeechOutput(service, Silent(), path, secondary_player=bridge)
            self.assertIs(await output.speak(Reply(source, "réponse")), True)
            self.assertTrue(bridge.played)
            self.assertTrue(bridge.ack)
            self.assertEqual(service.stream_calls, 1)
            self.assertFalse(service.synthesized)
            self.assertEqual(path.read_text(encoding="utf-8"), "")


    async def test_explicit_pcm_unavailable_uses_one_wav_in_classic_voice(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock, Mock

        services = SimpleNamespace(
            supports_streaming=False,
            stream_speech_pcm=Mock(side_effect=AssertionError("PCM not negotiated")),
            synthesize_speech=AsyncMock(return_value=SimpleNamespace(audio=b"wave", transcript="ok")))
        bridge = SimpleNamespace(
            reply_authorized=lambda source: True,
            play_pcm_stream_for_reply=AsyncMock(side_effect=AssertionError("PCM forbidden")),
            play_for_reply=AsyncMock(return_value=True),
            mark_voice_reply_played=Mock())
        player = SimpleNamespace(mode="ffplay", play=AsyncMock())
        source = Incoming("discord_voice", "A", "salut", channel="45",
                          voice_session_id="a" * 32, speaker_id=12, force_reply=True)
        with tempfile.TemporaryDirectory() as directory:
            output = SpeechOutput(services, player, Path(directory) / "subtitle.txt",
                                  secondary_player=bridge, adapter_mode=True, strict_routes=True)
            self.assertIsNone(output.start_early(source))
            await output.speak(Reply(source, "ok"))
        services.stream_speech_pcm.assert_not_called()
        services.synthesize_speech.assert_awaited_once()
        bridge.play_for_reply.assert_awaited_once_with(b"wave", source)
        bridge.play_pcm_stream_for_reply.assert_not_awaited()
        player.play.assert_not_awaited()

    async def test_all_channels_ffplay_does_not_disable_discord_pcm(self):
        """Local ffplay for the PC microphone must not force buffered Discord WAV."""
        class Services:
            settings = type("Settings", (), {"tts_model": "gpt-realtime-2.1-mini"})()
            stream_calls = 0
            async def synthesize_wav(self, _text):
                raise AssertionError("Discord PCM must not fall back to a full WAV")
            def stream_speech_pcm(self, _text):
                self.stream_calls += 1
                async def chunks():
                    yield b"\x01\x00" * 480
                return chunks()

        class LocalPlayer:
            mode = "ffplay"
            async def play(self, _wav):
                raise AssertionError("Local ffplay must not consume Discord PCM")

        class Bridge:
            received = 0
            def reply_authorized(self, _source):
                return True
            async def play_pcm_stream_for_reply(self, stream, _source):
                async for frame in stream:
                    self.received += len(frame)
                return True
            def mark_voice_reply_played(self, _source):
                pass

        source = Incoming("discord_voice", "A", "salut", channel="45",
                          voice_session_id="a" * 32, speaker_id=12, force_reply=True)
        with tempfile.TemporaryDirectory() as directory:
            service, bridge = Services(), Bridge()
            output = SpeechOutput(service, LocalPlayer(),
                                  Path(directory) / "subtitle.txt",
                                  secondary_player=bridge)
            # Early sentence streaming must be eligible with ffplay configured.
            turn = output.start_early(source)
            self.assertIsNotNone(turn)
            await turn.abort()
            await output.speak(Reply(source, "Bonjour."))
            self.assertEqual(service.stream_calls, 1)
            self.assertGreater(bridge.received, 0)
            self.assertEqual((Path(directory) / "subtitle.txt").read_text(encoding="utf-8"), "")


    async def test_unconfirmed_pcm_returns_false_without_retrying_wav(self):
        class Services:
            def __init__(self):
                self.calls = 0
            async def stream_speech_pcm(self, text):
                self.calls += 1
                yield bytes((1, 0))
            async def synthesize_wav(self, text):
                raise AssertionError("PCM must not be retried as WAV")
        services = Services()
        async def unconfirmed(stream, source):
            async for _ in stream:
                pass
            return False
        bridge = types.SimpleNamespace(reply_authorized=lambda source: True,
            play_pcm_stream_for_reply=AsyncMock(side_effect=unconfirmed),
            mark_voice_reply_played=AsyncMock())
        source = Incoming("discord_voice", "Fixture", "question", speaker_id=1,
                          voice_session_id="a" * 32)
        with tempfile.TemporaryDirectory() as directory:
            output = SpeechOutput(services, types.SimpleNamespace(mode="none"),
                Path(directory) / "subtitle.txt", secondary_player=bridge, strict_routes=True)
            self.assertIs(await output.speak(Reply(source, "réponse")), False)
            self.assertEqual(services.calls, 1)
            bridge.play_pcm_stream_for_reply.assert_awaited_once()
            bridge.mark_voice_reply_played.assert_not_called()


if __name__ == "__main__":
    unittest.main()
