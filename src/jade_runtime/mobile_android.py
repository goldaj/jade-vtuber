"""Expose only the current signed companion in the authenticated salon."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re


@dataclass(frozen=True)
class Companion:
    path: Path
    version: str
    digest: str
    size: int

    @classmethod
    def current(cls, directory):
        if not directory:
            return None
        try:
            root = Path(directory).resolve()
            folder = root / "android"
            pointer = folder / "jade-android.json"
            if (not pointer.is_file() or pointer.resolve().parent != folder
                    or pointer.is_symlink() or pointer.stat().st_size > 1024):
                return None
            info = json.loads(pointer.read_text(encoding="utf-8"))
            version, digest, size = info["version"], info["sha256"], info["size"]
            if (not re.fullmatch(r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}", version)
                    or not re.fullmatch(r"[a-f0-9]{64}", digest)
                    or not re.fullmatch(r"[a-f0-9]{64}", info["certificate"])
                    or type(size) is not int or not 1 <= size <= 128 * 1024 * 1024):
                return None
            package = folder / f"Jade-{digest}.apk"
            if (not package.is_file() or package.is_symlink() or package.resolve().parent != folder
                    or package.stat().st_size != size):
                return None
            return cls(package, version, digest, size)
        except (OSError, ValueError, TypeError, KeyError, RuntimeError):
            return None

    def markup(self, page):
        return page.replace(b'data-companion="" hidden',
                            f'data-companion="{self.digest}" data-version="{self.version}"'.encode("ascii"))

    def open_verified(self, route):
        """Hash the exact descriptor before streaming a large APK to the phone."""
        if route != f"/api/android/{self.digest}.apk":
            return None
        stream = None
        try:
            stream = self.path.open("rb")
            if hashlib.file_digest(stream, "sha256").hexdigest() == self.digest:
                stream.seek(0)
                return stream
        except OSError:
            pass
        if stream is not None:
            stream.close()
        return None
