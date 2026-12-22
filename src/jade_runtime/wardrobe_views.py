"""Offscreen r21 reference views for a visual body_state request.

Only the offline WebGL exporter handles the rig. The running game draws the
selected passes on a small in-memory surface. No camera, onscreen UI or atlas
is an input to the dialogue provider.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
from io import BytesIO
import json
import logging
from pathlib import Path
import struct
import zipfile

from .avatar_r21 import R21_MANIFEST, R21_MODEL, local_asset
from .wardrobe import Wardrobe, preset

LOG = logging.getLogger("jade.wardrobe")
FRAME = (384, 736)
RECT = struct.Struct("<4H")
_NAMES = {"green": "Robe verte", "gothic": "Robe rétro gothique", "winter": "Cozy hiver",
          "rose": "Rose poudré", "base": "Sous-vêtements", "local": "Local"}


@lru_cache(maxsize=8)
def _asset_hash(path, stamp):
    # Do not reread several atlases at each request. The key changes on replacement.
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def version():
    digest = hashlib.sha256(b"r21-rgba-v2")
    manifest = (R21_MODEL / R21_MANIFEST).read_bytes().replace(b"\r\n", b"\n")
    digest.update(manifest)
    digest.update((Path(__file__).parent / "mobile_web" / "dressing.js").read_bytes().replace(b"\r\n", b"\n"))
    refs = json.loads(manifest)["FileReferences"]
    for name in (refs["Moc"], *refs["Textures"]):
        path = local_asset(name, R21_MODEL)
        info = path.stat()
        digest.update(_asset_hash(path, (info.st_ino, info.st_size, info.st_mtime_ns)))
    return digest.hexdigest()


def key(look):
    def mask(items, choices):
        return sum(1 << i for i, item in enumerate(choices) if item in items)
    pieces = look.pieces()
    style = int(pieces["hair"] == "floral-long-bob")
    extras = mask(pieces["layers"], ("cardigan", "belt", "tights", "wrap", "ribbon", "socks"))
    gems = mask(pieces["jewels"], ("drops", "brooch"))
    return "/".join((pieces["top"], pieces["bottom"], str(extras), pieces["shoes"], str(style), str(gems)))


def passes(index, view):
    """Hair clips are the two frontmost drawings, independent of all garments."""
    sequence = index["table"].get(key(view))
    if not sequence:
        return None
    clip = view.pieces()["decoration"]
    if clip == "none":
        return sequence
    style = int(view.hair == "floral-long-bob")
    return [*sequence, index["clips"][f"{style}/{clip}"]]


def _surface(archive, sequence, cache=None):
    import pygame
    if cache is None:
        cache = {}
    screen = pygame.Surface(FRAME)
    screen.fill((248, 242, 231))
    for index in sequence:
        if index not in cache:
            entry = archive.getinfo(f"{index}.rgba")
            if entry.file_size > FRAME[0]*FRAME[1]*4 + RECT.size:
                raise ValueError("unexpected render pass")
            data = archive.read(entry)
            x, y, w, h = RECT.unpack_from(data)
            if x+w > FRAME[0] or y+h > FRAME[1] or len(data) != RECT.size+w*h*4:
                raise ValueError("unexpected render bounds")
            if not (w and h):
                continue
            cache[index] = pygame.image.frombytes(data[RECT.size:], (w, h), "RGBA"), (x, y)
        sprite, pos = cache[index]
        screen.blit(sprite, pos)
    return screen


class VisualState(dict):
    """Claims are JSON. Only the Responses adapter can attach the binary views."""
    def __init__(self, state, images):
        super().__init__(state)
        self.images = images


class WardrobeViews:
    def __init__(self, directory: Path, material):
        self.path = directory / "wardrobe" / "r21.zip"
        self.material = material

    def read(self, look, choice=None):
        """Read the sidecar separately so a missing export never hides the description."""
        card = None
        if self.material and ((look and look.local) or choice in ("local", "catalogue")):
            card = self.material.describe()
        if choice is None:
            return card, ()
        try:
            return card, self.frames(look, choice)
        except Exception as exc:
            # Decoding depends on the optional renderer and its native codecs.
            LOG.warning("Dressing r21 indisponible (%s)", type(exc).__name__)
            return card, ()

    def frames(self, look, choice=""):
        """Real neutral poses, never a guess about another device's selection."""
        requested = []
        if choice in ("", "wearing", "proposal"):
            if look and choice != "proposal":
                requested.append(("Tenue portée", look))
            if look and look.proposal and choice != "wearing":
                requested.append(("Essai de la proposition, non porté", look.preview()))
        else:
            for outfit, title in _NAMES.items():
                if choice in (outfit, "catalogue"):
                    requested.append(("Ensemble · " + title, Wardrobe(
                        **preset(outfit), shoes="auto", jewels="auto", hair=look.hair if look else "classic",
                        local=outfit == "local", section="", proposal=None,
                        decoration=look.decoration if look else "auto")))
        if not requested:
            return []
        import pygame
        images = []
        cache = {}  # One lookup only, never shared across registrations.
        with zipfile.ZipFile(self.path) as archive:
            index = json.loads(archive.read("index.json"))
            if index.get("version") != version():
                return []
            for title, view in requested:
                sequence = passes(index, view)
                if not sequence:
                    continue
                pieces = view.pieces()
                if "local" in (pieces["top"], pieces["bottom"]):
                    current = self.material.current() if self.material else None
                    if not current or index["material"] != current["sha256"]:
                        continue
                screen = _surface(archive, sequence, cache)
                buf = BytesIO()
                pygame.image.save(screen, buf, "wardrobe.jpg")
                data = buf.getvalue()
                if not data.startswith(b"\xff\xd8") or len(data) > 160_000:
                    raise ValueError("unexpected frame")
                images.append((title, data))
        return images
