"""Explicit private still-image intake, no storage or implicit provider calls."""
from __future__ import annotations

import base64
import binascii
import struct
import zlib

from .interaction_events import PrivateImagePayload

# 16 Dec 2026: only the built-in Windows text and colour reader reopens.
# Keep the separate general vision provider and external factories paused.
PRIVATE_VISION_ENABLED = False

MAX_PNG = 1_000_000
MAX_PIXELS = 4_000_000
MAX_IMAGE_BODY = 1_340_000
_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def private_png(encoded: str) -> bytes:
    """Accept bounded noninterlaced RGB(A) PNG only; remove ancillary metadata.

    Validate chunk CRC, dimensions, compressed scanline size and filter types.
    No decoder subprocess, URLs, paths, animation, EXIF or original filenames.
    """
    if not isinstance(encoded, str) or not 1 <= len(encoded) <= 4 * ((MAX_PNG + 2) // 3):
        raise ValueError("invalid encoded image size")
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError("invalid base64 image") from exc
    return validated_png(data, max_bytes=MAX_PNG, max_pixels=MAX_PIXELS)


def validated_png(data: bytes, *, max_bytes: int, max_pixels: int) -> bytes:
    """Validate already decoded PNG bytes with the calling channel's limits."""
    if not data.startswith(_SIGNATURE) or len(data) > max_bytes:
        raise ValueError("invalid PNG")
    pos, count, header, ended, interrupted = 8, 0, None, False, False
    pixels, clean = [], bytearray(_SIGNATURE)
    while pos < len(data):
        count += 1
        if count > 256 or len(data) - pos < 12:
            raise ValueError("invalid PNG chunk")
        length = struct.unpack_from(">I", data, pos)[0]
        end = pos + 12 + length
        if end > len(data):
            raise ValueError("truncated PNG")
        kind, payload = data[pos+4:pos+8], data[pos+8:end-4]
        if (not all(65 <= c <= 90 or 97 <= c <= 122 for c in kind)
                or kind[2] & 32 or zlib.crc32(kind + payload) != struct.unpack_from(">I", data, end-4)[0]):
            raise ValueError("invalid PNG chunk")
        if header is None:
            if kind != b"IHDR" or length != 13:
                raise ValueError("missing PNG header")
            w, h, depth, colour, compression, filtering, interlace = struct.unpack(">IIBBBBB", payload)
            if (not 1 <= w <= 4096 or not 1 <= h <= 4096 or w * h > max_pixels
                    or depth != 8 or colour not in (2, 6) or any((compression, filtering, interlace))):
                raise ValueError("unsupported PNG layout")
            stride = 1 + w * (3 if colour == 2 else 4)
            header = payload
            clean.extend(data[pos:end])
        elif kind == b"IDAT":
            if interrupted:
                raise ValueError("nonconsecutive PNG data")
            pixels.append(payload)
            clean.extend(data[pos:end])
        elif kind == b"IEND":
            if length or not pixels or end != len(data):
                raise ValueError("invalid PNG end")
            clean.extend(data[pos:end])
            ended = True
        else:
            if not (kind[0] & 32) or kind in (b"acTL", b"fcTL", b"fdAT", b"tRNS"):
                raise ValueError("unsupported PNG chunk")
            if pixels:
                interrupted = True
        pos = end
    if not ended:
        raise ValueError("incomplete PNG")
    expected = stride * h
    try:
        decoder = zlib.decompressobj()
        rows = decoder.decompress(b"".join(pixels), expected + 1)
    except zlib.error as exc:
        raise ValueError("invalid PNG data") from exc
    if (len(rows) != expected or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
            or any(rows[i] > 4 for i in range(0, expected, stride))):
        raise ValueError("invalid PNG scanlines")
    return bytes(clean)


def private_image(encoded: str) -> PrivateImagePayload:
    """Validate/sanitize once and retain the result by reference."""
    return PrivateImagePayload(private_png(encoded))


class PrivatePerception:
    """One explicit, trusted local vision adapter; no fallback or side effects.

    An adapter declaring local_only must be selected by trusted composition,
    never by user input or a model. The declaration is not a network sandbox.
    """
    def __init__(self, backend):
        if getattr(backend, "local_only", False) is not True or not callable(getattr(backend, "describe_png", None)):
            raise ValueError("explicit local vision adapter required")
        self.backend = backend

    async def describe(self, png, question):
        result = await self.backend.describe_png(png, question)
        if not isinstance(result, str) or not 1 <= len(result.strip()) <= 4000:
            raise ValueError("invalid vision result")
        return result.strip()

def reader_enabled(vision) -> bool:
    """An authenticated upload can reach only the composed local reader."""
    if PRIVATE_VISION_ENABLED:
        return True
    if isinstance(vision, PrivatePerception):
        from .local_image import WindowsImageReader
        return isinstance(vision.backend, WindowsImageReader)
    return False
