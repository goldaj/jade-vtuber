"""DEV-082: isolated adapter construction, failure, lifecycle and classic wiring."""
import tempfile
import unittest
from contextlib import AsyncExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.jade_runtime.config import Settings
from src.jade_runtime.runtime_providers import RuntimeProviders, ProviderScope
from src.jade_runtime.output import AudioOutput, SpeechOutput
from src.jade_runtime.messages import Incoming, Reply
from src.jade_runtime.web_search import build_web_search_service


class FakeChat:
    def __init__(self):
        self.calls = []
        self.closed = 0

    async def complete(self, messages):
        self.calls.append(messages)
        return "[INTENT:neutral] Réponse locale."

    async def close(self):
        self.closed += 1


class FakeSpeech:
    def __init__(self):
        self.intents = []

    async def transcribe_wav(self, audio):
        return "Texte synthétique"

    async def synthesize_speech(self, text, *, intent="neutral"):
        self.intents.append(intent)
        return SimpleNamespace(audio=b"synthetic audio", transcript=text)


class FakeSearch:
    async def search(self, query, *, max_results, timeout):
        raise AssertionError("construction must not call search")


class RuntimeProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_console_explicit_chat_without_openai(self):
        import main
        chat = FakeChat()
        settings = Settings(memory_enabled=False, web_enabled=False)
        with patch.object(main.Settings, "load", return_value=settings), \
                patch.object(main, "OpenAIServices", side_effect=AssertionError("network fallback")), \
                patch("builtins.input", side_effect=["Bonjour Jade", "/exit"]):
            await main.console(live=True, providers=RuntimeProviders(chat=lambda _: chat))
        self.assertEqual(len(chat.calls), 1)
        self.assertEqual(chat.closed, 1)
        self.assertIn("Bonjour Jade", str(chat.calls[0]))

    async def test_validation_before_factory_and_no_demo_override(self):
        import main
        def fail(_):
            raise AssertionError("factory must not run")
        selection = RuntimeProviders(chat=fail)
        with self.assertRaisesRegex(ValueError, "speech factory"):
            selection.validate(speech_required=True, web_required=False)
        with self.assertRaisesRegex(ValueError, "web factory"):
            selection.validate(speech_required=False, web_required=True)
        with self.assertRaisesRegex(ValueError, "spend collector"):
            RuntimeProviders(chat=fail, discord_live=fail).validate(
                speech_required=False, web_required=False)
        with patch.object(main.Settings, "load", return_value=Settings(memory_enabled=False)):
            with self.assertRaisesRegex(ValueError, "demo remains offline"):
                await main.console(providers=selection)

    async def test_scope_shared_instance_and_invalid_factory_cleanup(self):
        adapter = FakeChat()
        invalid = FakeChat()
        async with AsyncExitStack() as stack:
            scope = ProviderScope(stack)
            self.assertIs(scope.make("chat", lambda _: adapter, None, ("complete",)), adapter)
            self.assertIs(scope.make("other", lambda _: adapter, None, ("complete",)), adapter)
            with self.assertRaisesRegex(ValueError, "missing required capabilities"):
                scope.make("speech", lambda _: invalid, None, ("transcribe_wav",))
            with self.assertRaisesRegex(ValueError, "unavailable"):
                scope.make("web", lambda _: None, None, ("search",))
        self.assertEqual(adapter.closed, 1)
        self.assertEqual(invalid.closed, 1)

    async def test_intent_aware_speech_and_explicit_search(self):
        from dataclasses import replace
        with tempfile.TemporaryDirectory() as tmp:
            speech = FakeSpeech()
            output = SpeechOutput(speech, AudioOutput("none"), Path(tmp) / "subtitle.txt",
                                  adapter_mode=True)
            await output.speak(Reply(Incoming("console", "test", "Bonjour"), "Salut",
                                     intent="joy"))
            self.assertEqual(speech.intents, ["joy"])
            search = FakeSearch()
            settings = replace(Settings(), web_enabled=True, web_log_dir=tmp)
            service = build_web_search_service(settings, provider=search)
            self.assertIs(service.provider, search)
            self.assertIsNone(build_web_search_service(replace(settings, web_enabled=False),
                                                        provider=search))
