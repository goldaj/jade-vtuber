"""Speech-only playback gain, with a smooth ceiling and no look-ahead.

The gain is applied at the final speaker boundary, never to microphone input,
provider audio transport, recordings, or room ambience.
"""
from array import array
from functools import lru_cache
from io import BytesIO
import math
import sys
import wave


@lru_cache(maxsize=2)
def prepare_voice_gain(gain: float) -> tuple[int, ...]:
    """Table indexed by signed PCM16 values (negative Python indices work)."""
    if gain not in (2.0, 3.0):
        raise ValueError("unsupported voice gain")

    def limit(sample: int) -> int:
        level = abs(sample / 32768) * gain
        limited = level if level <= .65 else .65 + .33 * (1 - math.exp(-(level - .65) / .33))
        return round(math.copysign(limited * 32768, sample))

    return tuple(limit(i if i < 32768 else i - 65536) for i in range(65536))


def boost_pcm16(pcm: bytes, gain: float = 2.0) -> bytes:
    """Preserve PCM16LE sample count, silence, channels and frame boundaries."""
    if not pcm or gain == 1.0:
        return pcm
    samples = array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    table = prepare_voice_gain(gain)
    output = array("h", map(table.__getitem__, samples))
    if sys.byteorder != "little":
        output.byteswap()
    return output.tobytes()


def boost_wav(data: bytes, gain: float = 2.0) -> bytes:
    """Boost supported PCM16 WAV; leave other formats to the existing player."""
    try:
        with wave.open(BytesIO(data), "rb") as reader:
            if reader.getsampwidth() != 2 or reader.getcomptype() != "NONE":
                return data
            params = reader.getparams()
            pcm = reader.readframes(params.nframes)
        if len(pcm) != params.nframes * params.nchannels * params.sampwidth:
            return data
        result = BytesIO()
        with wave.open(result, "wb") as writer:
            writer.setparams(params)
            writer.writeframes(boost_pcm16(pcm, gain))
        return result.getvalue()
    except (wave.Error, EOFError, ValueError):
        return data
