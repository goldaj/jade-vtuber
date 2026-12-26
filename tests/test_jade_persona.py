"""Offline tests for Jade's standard prompt and its explicit private override."""
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.jade_runtime.assets import load_prompt
from src.jade_runtime.cognitive_identity import volatile_identity
from src.jade_runtime.dialogue import REPLY_LENGTH_PROMPT
from src.jade_runtime.live_bridge import _opening_instructions
from src.jade_runtime.live_config import MAX_INSTRUCTION_BYTES, LiveConfig
from src.jade_runtime.messages import Incoming

ROOT = Path(__file__).resolve().parents[1]


class JadePersonaTests(unittest.TestCase):
    def standard_prompt(self):
        with patch("src.jade_runtime.assets.environ", side_effect=lambda key, default="": default):
            return load_prompt(ROOT)

    def test_standard_prompt_reserves_papa_for_exceptional_moments(self):
        loaded = self.standard_prompt()
        # The public demo export intentionally swaps the personal prompt for
        # a neutral template and must not expose the creator's persona.
        template = ROOT / "config/templates/prompt_chat.public.txt"
        if loaded == template.read_text(encoding="utf-8"):
            self.skipTest("public preview persona intentionally neutral")
        self.assertIn("Goldaj est ton créateur et ton père", loaded)
        self.assertIn("ce lien familial est réservé à goldaj", loaded.lower())
        self.assertIn("pudeur", loaded)
        self.assertIn("Par défaut, parle-lui sans surnom", loaded)
        self.assertIn("« papa » à un moment exceptionnel de tendresse familiale", loaded)
        self.assertIn("ne le répète pas", loaded)

    def test_full_persona_and_adaptive_length_leave_room_for_live_preferences(self):
        prompt = self.standard_prompt()
        # About 5 KB of synthetic style preferences, including the extra voice pace instructions.
        rules = ((1, "debit", "global", "rapide"), (2, "concision", "global", "courte")) + tuple(
            (i, f"libre:style{i}", "global", f"Situation {i}. " + "préférence " * 25)
            for i in range(3, 13))
        identity = replace(volatile_identity(prompt), rules=rules)
        config = LiveConfig(voice_id="voice_fixture", voice_style="friponne")
        for channel in ("mobile", "discord_voice"):
            with self.subTest(channel=channel):
                instructions, _, revision = _opening_instructions(
                    config, identity, Incoming(channel, "Goldaj", "Salut !"), "")
                rendered = config.render_instructions(instructions)
                self.assertIn(prompt, rendered)
                self.assertIn(REPLY_LENGTH_PROMPT, rendered)
                self.assertIsNotNone(revision, "Some supervised preferences were deferred")
                self.assertLessEqual(len(rendered.encode()), MAX_INSTRUCTION_BYTES)

    def test_private_override_is_respected_verbatim(self):
        with TemporaryDirectory() as tmp:
            custom = Path(tmp) / "persona.txt"
            expected = "Tu es une Jade fictive, vive et très concise."
            custom.write_text(expected, encoding="utf-8")

            def environ(key, default=""):
                return str(custom) if key == "JADE_PROMPT_FILE" else default

            with patch("src.jade_runtime.assets.environ", side_effect=environ):
                loaded = load_prompt(Path(tmp))
        self.assertEqual(loaded, expected)
