"""Isolated r21 Live2D window for the main Jade runtime.

Run on the main thread of a child process. The parent sends one JSON object per
line on stdin: {"type":"mouth","value":0.0..1.0},
{"type":"motion","value":"curious","variant":0}, {"type":"outfit","value":"base"}, an expression reset,
or {"type":"stop"}. No API key,
transcript or audio is needed here. The original model is read-only.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import threading
import time

if __package__:
    from .avatar_r21 import INTENT_GROUPS, R21_OUTFITS, native_manifest
else:  # Parent starts the absolute script with a minimal environment.
    from avatar_r21 import INTENT_GROUPS, R21_OUTFITS, native_manifest

EXPRESSIONS = ("Smile", "Sad", "Angry")
NEUTRAL_EXPRESSION = "Neutral"


class AvatarControls:
    """Latest-value mailbox; audio callbacks cannot accumulate an unbounded queue."""

    def __init__(self, outfit=R21_OUTFITS[0]):
        self._lock = threading.Lock()
        self._outfit = R21_OUTFITS.index(outfit)
        self._level = 0.0
        self._updated = 0.0
        self._expression = None
        self.stopped = threading.Event()

    def accept(self, line: str) -> bool:
        if not isinstance(line, str) or len(line) > 1024:
            return False
        try:
            message = json.loads(line)
        except (ValueError, TypeError):
            return False
        if not isinstance(message, dict):
            return False
        if message.get("type") == "stop":
            self.stopped.set()
            return True
        value = message.get("value")
        if message.get("type") == "outfit":
            if not isinstance(value, str) or value not in R21_OUTFITS:
                return False
            with self._lock:
                self._outfit = R21_OUTFITS.index(value)
            return True
        if message.get("type") == "motion":
            variant = message.get("variant")
            if (not isinstance(value, str) or value not in INTENT_GROUPS
                    or type(variant) is not int or variant not in (0, 1)):
                return False
            with self._lock:
                self._expression = (INTENT_GROUPS[value], variant)
            return True
        if message.get("type") == "expression":
            if not isinstance(value, str) or value not in (*EXPRESSIONS, NEUTRAL_EXPRESSION):
                return False
            with self._lock:
                self._expression = value
            return True
        if (message.get("type") != "mouth" or type(value) not in (int, float)
                or not 0 <= value <= 1 or not math.isfinite(value)):
            return False
        with self._lock:
            self._level = float(value)
            self._updated = time.monotonic()
        return True

    def outfit(self) -> int:
        with self._lock:
            return self._outfit

    def level(self, *, now=None) -> float:
        at = time.monotonic() if now is None else now
        with self._lock:
            # Return to rest if a parent or its audio thread disappears.
            return self._level if at - self._updated <= 0.5 else 0.0

    def take_expression(self) -> str | tuple[str, int] | None:
        """Read and clear the latest requested expression without queue growth."""
        with self._lock:
            value, self._expression = self._expression, None
            return value


def _apply_expression(model, expression: str) -> None:
    """Replace the active expression; neutral resets all expression overlays."""
    if expression not in (*EXPRESSIONS, NEUTRAL_EXPRESSION):
        raise ValueError("Expression inconnue")
    model.ResetExpressions()
    if expression != NEUTRAL_EXPRESSION:
        model.SetExpression(expression)


def _animate(model, command, elapsed, mouth, outfit=None):
    if isinstance(command, tuple):
        group, index = command
        model.ResetExpressions()
        model.StartMotion(group, index, 3)
    else:
        if command is not None:
            _apply_expression(model, command)
        if command == NEUTRAL_EXPRESSION or model.IsMotionFinished():
            model.StartMotion("Idle", 0, 3)
    model.Update(elapsed)
    if outfit is not None:
        model.SetParamById("ParamJadeOutfit", float(outfit))
    # Audio is the last writer. Motion curves may change the smile, never lip sync.
    model.SetParamById("ParamMouthOpenY", mouth)


def _read_commands(stream, controls: AvatarControls) -> None:
    if stream is None:
        controls.stopped.set()
        return
    try:
        while not controls.stopped.is_set():
            line = stream.readline(1025)
            if not line:
                break
            if len(line) > 1024 or not line.endswith("\n"):
                # Discard oversized/partial records; never parse their suffix.
                while line and not line.endswith("\n"):
                    line = stream.readline(1025)
                continue
            controls.accept(line)
    except (OSError, ValueError, UnicodeError):
        pass
    finally:
        controls.stopped.set()


def run_renderer(model_dir: Path | str, *, input_stream=None, hidden=False,
                 max_frames=None, outfit=R21_OUTFITS[0]) -> None:
    """Display the actual r21 model, looping its idle and applying mouth levels.

    `hidden`/`max_frames` are for automated rendering checks, not a visual QA.
    `input_stream` must provide newline-delimited JSON in normal operation.
    Raises on missing files, graphics initialization or model-loading failure.
    """
    import pygame
    import live2d

    model_path = native_manifest(Path(model_dir).resolve())
    if max_frames is not None and (type(max_frames) is not int or not 1 <= max_frames <= 10000):
        raise ValueError("invalid frame limit")
    controls = AvatarControls(outfit)
    if input_stream is not None:
        threading.Thread(target=_read_commands, args=(input_stream, controls),
                         name="jade-avatar-control", daemon=True).start()
    elif max_frames is None:
        raise ValueError("avatar control stream required")

    model = None
    initialized = False
    try:
        pygame.display.init()
        live2d.init()
        initialized = True
        flags = pygame.DOUBLEBUF | pygame.OPENGL
        if hidden:
            flags |= pygame.HIDDEN
        pygame.display.set_caption("Jade — modèle animé r21")
        pygame.display.set_mode((640, 700), flags)
        live2d.glInit()
        model = live2d.Model()
        model.LoadModelJson(str(model_path))
        model.Resize(640, 700)
        ids = model.GetParamIds()
        has_outfits = "ParamJadeOutfit" in ids
        if "ParamMouthOpenY" not in ids:
            raise ValueError("Paramètre de bouche absent du modèle")
        if not set(EXPRESSIONS).issubset(model.GetExpressions()):
            raise ValueError("Expressions attendues absentes du modèle")
        model.SetAutoBlink(True)
        model.SetAutoBreath(True)
        for group in ("Idle", *INTENT_GROUPS.values()):
            if model.GetMotionCount(group) < (1 if group == "Idle" else 2):
                raise ValueError("Mouvements du modèle incomplets")
        model.StartMotion("Idle", 0, 3)
        clock = pygame.time.Clock()
        mouth = 0.0
        frames = 0
        while not controls.stopped.is_set():
            elapsed = min(clock.tick(30) / 1000.0, 0.1)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    controls.stopped.set()
            if controls.stopped.is_set():
                break
            mouth += (controls.level() - mouth) * 0.5
            selection = controls.outfit() if has_outfits else None
            _animate(model, controls.take_expression(), elapsed, mouth, selection)
            if max_frames is not None and selection is not None:
                if model.GetParamValueById("ParamJadeOutfit") != selection:
                    raise ValueError("Tenue non appliquée")
            live2d.clearBuffer(0.13, 0.16, 0.18, 1.0)
            model.Draw()
            pygame.display.flip()
            frames += 1
            if frames == 1 and sys.stdout is not None:
                print("JADE_AVATAR_READY", flush=True)
            if max_frames is not None and frames >= max_frames:
                break
    finally:
        # Release model before disposing Cubism/OpenGL and destroying its window.
        model = None
        if initialized:
            live2d.dispose()
        pygame.quit()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Jade : modèle Live2D r21")
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--outfit", choices=R21_OUTFITS, default=R21_OUTFITS[0])
    parser.add_argument("--smoke-test", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        run_renderer(args.model_dir, input_stream=None if args.smoke_test else sys.stdin,
                     hidden=args.smoke_test, max_frames=45 if args.smoke_test else None, outfit=args.outfit)
    except Exception:
        # Avoid sending file paths or any environment value to the parent UI.
        if sys.stderr is not None:
            print("Impossible de démarrer le modèle animé Jade.", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
