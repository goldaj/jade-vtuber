"""Voice payload and conversation continuity, synthetic frames only."""
import io
import random
import struct
import unittest
from unittest.mock import patch
import wave

from src.jade_runtime import discord_live_provider as live
from src.jade_runtime.discord_voice import (
    MAX_TURN_BYTES, _VoiceChunk, _expects_continuation, _nearby_suffix, _speech_upload,
)


class AudioCostTests(unittest.TestCase):
    def test_exact_dual_mono_and_true_stereo_preserve_quiet_end_and_rate(self):
        for last, channels in (((1, 1), 1), ((0, 1), 2), ((256, 0), 2), ((-1, 1), 2)):
            data = struct.pack("<hh", 1523, 1523) * 6400 + bytes(4800) + struct.pack("<hh", *last)
            with self.subTest(last=last), wave.open(io.BytesIO(_speech_upload(data + bytes(96000)))) as wav:
                self.assertEqual((wav.getnchannels(), wav.getframerate()), (channels, 48000))
                self.assertEqual(wav.getnframes(), len(data) // 4 + 5760)
                frames = wav.readframes(len(data) // 4)
                if channels == 1:
                    frames = b"".join(struct.pack("<hh", value, value) for value, in struct.iter_unpack("<h", frames))
                self.assertEqual(data, frames)

    def test_stateful_filter_matches_scalar_for_irregular_splits_and_silence(self):
        source = random.Random(42).randbytes(10017) + bytes(23199) + struct.pack("<hh", -5000, 6000) * 830
        with patch.object(live, "_np", None):
            reference = live.PCM48StereoTo24Mono().feed(source)
        for size in (37, 513, 1024, 1793, 3840):
            stream = live.PCM48StereoTo24Mono()
            self.assertEqual(b"".join(stream.feed(source[i:i+size])
                             for i in range(0, len(source), size)), reference, size)

    def test_adjacency_requires_same_capture_no_overlap_and_finite_total(self):
        from dataclasses import replace
        seed = _VoiceChunk(12, "Alice", bytes(48000), 2, "one", 4, finished=25)
        self.assertTrue(_nearby_suffix(seed, replace(seed, finished=25.8)))
        for change in (dict(finished=28), dict(generation=3), dict(audio_epoch=5), dict(user_id=14),
                       dict(during_playback=True), dict(session_id="two"), dict(pcm=bytes(MAX_TURN_BYTES))):
            self.assertFalse(_nearby_suffix(seed, replace(seed, **change)))
        for text in ("Jade, j’aimerais que", "Il part parce que…", "C’est prêt pour le"):
            self.assertTrue(_expects_continuation(text))
        for text in ("Est-ce que tu peux ?", "Oui, on commence.", "Je termine ma phrase"):
            self.assertFalse(_expects_continuation(text))
