"""Read a voluntarily submitted image on the Jade PC, without a cloud provider."""
from __future__ import annotations

import asyncio
import base64
from collections import Counter
import colorsys
import json
import os
from pathlib import Path
import struct
import subprocess
import threading

from .avatar import child_environment

_SCRIPT = Path(__file__).with_name("read_image.ps1")
_READER = threading.Lock()


def _colour(pixel: int) -> str:
    r, g, b = ((pixel >> offset & 255) / 255 for offset in (16, 8, 0))
    hue, light, saturation = colorsys.rgb_to_hls(r, g, b)
    if light < .09:
        return "noir"
    if light > .92:
        return "blanc"
    if saturation < .16:
        return "gris"
    degree = hue * 360
    if 13 <= degree < 45 and light < .4:
        return "brun"
    if (degree >= 324 or degree < 13) and light > .62:
        return "rose"
    for upper, colour in ((13, "rouge"), (43, "orange"), (69, "jaune"), (159, "vert"),
                          (193, "turquoise"), (252, "bleu"), (291, "violet"),
                          (339, "rose"), (361, "rouge")):
        if degree < upper:
            return colour


def _describe(report: dict, size: tuple[int, int]) -> str:
    samples = report["samples"]
    if len(samples) != 216:
        raise ValueError("incomplete colour grid")
    colours = Counter(_colour(pixel) for pixel in samples if 0 <= pixel <= 0xffffff)
    palette = ", ".join(name for name, count in colours.most_common(3) if count >= 5)
    width, height = size
    shape = "carrée" if width == height else ("paysage" if width > height else "portrait")
    parts = [f"Image {shape} · {width} × {height} px"]
    if palette:
        parts.append("Couleurs dominantes estimées — " + palette + ".")
    if not report["available"]:
        parts.append("La lecture de texte Windows est indisponible sur ce PC.")
    else:
        text = "\n".join(" ".join(line.split()) for line in report["lines"] if line.strip())
        if text:
            excerpt = text if len(text) <= 3500 else text[:3500] + "\n[Extrait limité à 3 500 caractères]"
            parts.append("Texte lu sur le PC, à vérifier\n" + excerpt)
        else:
            parts.append("Je n’ai pas pu lire de texte. Un recadrage peut aider.")
    return "\n\n".join(parts)


class WindowsImageReader:
    """Short-lived WinRT OCR, serialized even if a waiting client disconnects."""

    local_only = True

    def __init__(self, executable: Path):
        self.executable = executable

    @classmethod
    def available(cls):
        if os.name == "nt" and _SCRIPT.is_file() and os.environ.get("SystemRoot"):
            exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
            if exe.is_file():
                return cls(exe)
        return None

    def _read(self, png: bytes) -> str:
        # The gateway has already validated PNG structure and stripped metadata.
        if not _READER.acquire(blocking=False):
            raise asyncio.QueueFull
        try:
            result = subprocess.run(
                [str(self.executable), "-NoProfile", "-NoLogo", "-NonInteractive", "-File", str(_SCRIPT)],
                input=base64.b64encode(png), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.IDLE_PRIORITY_CLASS,
                env=child_environment(os.environ), timeout=18,
            )
            if result.returncode or not result.stdout:
                raise RuntimeError("local image reader unavailable")
            return _describe(json.loads(result.stdout), struct.unpack_from(">II", png, 16))
        except subprocess.TimeoutExpired:
            raise TimeoutError("local image reader timed out") from None
        finally:
            _READER.release()

    async def describe_png(self, png: bytes, question: str) -> str:
        # Free-form interpretation belongs to an explicitly sent chat draft.
        return await asyncio.to_thread(self._read, png)
