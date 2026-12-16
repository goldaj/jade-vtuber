"""Classic speech output only, in 24 kHz mono signed 16-bit PCM."""

PCM_BYTES_PER_SECOND = 24_000 * 2
MAX_TTS_PCM_BYTES = 135 * PCM_BYTES_PER_SECOND
# Allow two extra seconds for the pitch filter's tail. Even with a WAV header
# this stays below the mobile response limit of 7,000,000 bytes.
MAX_PLAYBACK_PCM_BYTES = MAX_TTS_PCM_BYTES + 2 * PCM_BYTES_PER_SECOND
PLAYBACK_TIMEOUT_SECONDS = MAX_PLAYBACK_PCM_BYTES // PCM_BYTES_PER_SECOND + 20
# One wall clock for the classic output lane (queue, TTS, DSP and playback).
# Provider inactivity, individual drivers and mobile HTTP keep shorter bounds.
CLASSIC_TURN_SECONDS = 180
PCM_DRAIN_SECONDS = 120


def classic_turn_seconds(api_timeout):
    """Total budget, never reset between synthesis and playback."""
    return min(CLASSIC_TURN_SECONDS, api_timeout + PLAYBACK_TIMEOUT_SECONDS)
