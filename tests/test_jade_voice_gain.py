"""Synthetic speech-output gain; no microphone, Discord account or AI."""
from io import BytesIO
import struct
import unittest
import wave

from src.jade_runtime.discord_pcm import DiscordPCMBuffer, FRAME_BYTES
from src.jade_runtime.voice_gain import boost_pcm16, boost_wav


class VoiceGainTests(unittest.TestCase):
    def test_quiet_gain_and_soft_ceiling(self):
        values = [-32768, -20000, -1000, 0, 1000, 20000, 32767]
        original = struct.pack("<7h", *values)
        for gain in (2.0, 3.0):
            output = struct.unpack("<7h", boost_pcm16(original, gain))
            self.assertEqual(output[2:5], (-1000 * gain, 0, 1000 * gain))
            self.assertEqual(list(output), sorted(output))
            self.assertLess(max(map(abs, output)), 0.98 * 32768)
            self.assertEqual(len(boost_pcm16(original, gain)), len(original))
        self.assertEqual(boost_pcm16(bytes(3840)), bytes(3840))
        self.assertEqual(boost_pcm16(b""), b"")

    def test_wav_preserves_format_and_duration(self):
        original = BytesIO()
        with wave.open(original, "wb") as writer:
            writer.setparams((2, 2, 24000, 0, "NONE", "not compressed"))
            writer.writeframes(struct.pack("<4h", 1000, -1000, 0, 32767))
        with wave.open(BytesIO(boost_wav(original.getvalue())), "rb") as reader:
            self.assertEqual((reader.getnchannels(), reader.getsampwidth(),
                              reader.getframerate(), reader.getnframes()), (2, 2, 24000, 2))
            self.assertEqual(struct.unpack("<4h", reader.readframes(2))[:3], (2000, -2000, 0))
        self.assertEqual(boost_wav(b"not wav"), b"not wav")


class DiscordGainTests(unittest.IsolatedAsyncioTestCase):
    async def test_boosted_output_preserves_frame_and_raw_observer(self):
        observed = []
        buffer = DiscordPCMBuffer(on_frame=observed.append, voice_gain=3.0)
        await buffer.feed(struct.pack("<h", 1000) * 480)
        result = buffer.read()
        self.assertEqual(len(result), FRAME_BYTES)
        self.assertEqual(struct.unpack_from("<h", result)[0], 3000)
        self.assertEqual(struct.unpack_from("<h", observed[0])[0], 1000)
        self.assertEqual(buffer.read(), bytes(FRAME_BYTES))
