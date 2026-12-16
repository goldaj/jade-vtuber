"""DEV-082: isolated adapter construction, failure, lifecycle and classic wiring."""
import tempfile
import unittest
from contextlib import AsyncExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.jade_runtime.config import Settings
from src.jade_runtime.runtime_providers import RuntimeProviders, ProviderScope, RuntimeComponents
from src.jade_runtime.output import AudioOutput, SpeechOutput
from src.jade_runtime.messages import Incoming, Reply
from src.jade_runtime.web_search import build_web_search_service, SearchHit, SearchResponse
from src.jade_runtime.live_config import LiveConfig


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
    name = "synthetic"

    def __init__(self):
        self.calls = 0
        self.fail = False

    async def search(self, query, *, max_results, timeout):
        self.calls += 1
        if self.fail:
            raise OSError("synthetic unavailable")
        return SearchResponse((SearchHit("Exemple", "https://example.invalid", "Résultat"),))


class RuntimeProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_console_explicit_chat_without_openai(self):
        import main
        chat = FakeChat()
        settings = Settings(memory_enabled=False, memory_curator_enabled=False, web_enabled=False)
        with patch.object(main.Settings, "load", return_value=settings), \
                patch.object(main, "OpenAIServices", side_effect=AssertionError("network fallback")), \
                patch.object(main, "load_prompt", return_value="Tu es Jade."), \
                patch("builtins.input", side_effect=["Bonjour Jade", "/exit"]):
            await main.console(live=True, providers=RuntimeProviders(chat=lambda _: chat))
        self.assertEqual(len(chat.calls), 1)
        self.assertEqual(chat.closed, 1)
        self.assertIn("Bonjour Jade", str(chat.calls[0]))

    async def test_mission_release_lock_leaves_memory_and_dialogue_available(self):
        import main
        import sqlite3
        from contextlib import closing
        from src.jade_runtime.mission_config import MISSIONS_ENABLED
        from src.jade_runtime.runtime_actions import RUNTIME_TOOL, RUNTIME_PROMPT
        self.assertIs(MISSIONS_ENABLED, False)
        self.assertNotIn("automation_status", RUNTIME_TOOL["function"]["parameters"]["properties"]["operation"]["enum"])
        self.assertNotIn("!jade-mission lancer", RUNTIME_PROMPT)
        chat = FakeChat()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "memory.sqlite3"
            settings = Settings(memory_enabled=True, memory_curator_enabled=False,
                                web_enabled=False, memory_db_path=str(path))
            def forbidden_local(_settings):
                raise AssertionError("disabled local mission adapter was constructed")
            with patch.object(main.Settings, "load", return_value=settings), \
                    patch.object(main, "load_prompt", return_value="Jade."), \
                    patch.object(main, "OpenAIServices", side_effect=AssertionError("network fallback")), \
                    patch("src.jade_runtime.mission_engine.MissionEngine", side_effect=AssertionError("mission engine constructed")), \
                    patch("builtins.input", side_effect=["!jade-mission lancer diagnostic", "!jade-routine activer bilan 1",
                                                        "Bonjour Jade", "/exit"]):
                await main.console(live=True, providers=RuntimeProviders(chat=lambda _: chat, mission_local=forbidden_local))
            with closing(sqlite3.connect(path)) as db:
                tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertFalse(any(name.startswith(("jade_mission", "jade_routine")) for name in tables))
            self.assertIn("memories", tables)
        self.assertEqual(len(chat.calls), 1)
        self.assertIn("Bonjour Jade", str(chat.calls[0]))

    async def test_registered_contract_negotiates_declared_capabilities_and_lifecycle(self):
        from src.jade_runtime.provider_contracts import AdapterDeclaration, describe_chat, explicit_pcm_factory
        class Adapter(FakeChat):
            jade_contract = AdapterDeclaration("chat")
            async def complete_with_tools(self, messages, actions):
                raise AssertionError("not declared")
            async def complete_stream(self, messages):
                yield "not declared"
        adapter = Adapter()
        async with AsyncExitStack() as stack:
            scope = ProviderScope(stack)
            self.assertIs(scope.registered("chat", lambda: adapter), adapter)
            self.assertFalse(describe_chat(adapter).tools)
            self.assertFalse(describe_chat(adapter).streaming)
            row = next(r for r in scope.contract_report()["families"] if r["family"] == "chat")
            self.assertEqual(row["mode"], "declared_v1")
            self.assertEqual(row["capabilities"], [])
            with self.assertRaisesRegex(ValueError, "duplicate"):
                scope.registered("chat", lambda: adapter)
        self.assertEqual(adapter.closed, 1)
        self.assertEqual(next(r for r in scope.contract_report()["families"] if r["family"] == "chat")["lifecycle"],
                         "closed")
        class Invalid(FakeChat):
            jade_contract = AdapterDeclaration("chat", version=2)
        invalid = Invalid()
        async with AsyncExitStack() as stack:
            scope = ProviderScope(stack)
            with self.assertRaisesRegex(ValueError, "incompatible declared"):
                scope.registered("chat", lambda: invalid)
            self.assertEqual(next(r for r in scope.contract_report()["families"] if r["family"] == "chat")["status"],
                             "rejected")
        self.assertEqual(invalid.closed, 1)
        class Speech(FakeSpeech):
            supports_streaming = True
            jade_contract = AdapterDeclaration("speech")
            def stream_speech_pcm(self, text, *, intent):
                raise AssertionError("undeclared PCM")
        self.assertIsNone(explicit_pcm_factory(Speech()))

    async def test_optional_web_startup_failure_never_falls_back_to_native_provider(self):
        import main
        chat = FakeChat()
        def unavailable(_settings):
            raise OSError("private synthetic error")
        with tempfile.TemporaryDirectory() as tmp:
            settings = Settings(memory_enabled=False, memory_curator_enabled=False,
                                web_enabled=True, web_log_dir=tmp)
            with patch.object(main.Settings, "load", return_value=settings), \
                    patch.object(main, "load_prompt", return_value="Jade."), \
                    patch.object(main, "OpenAIServices", side_effect=AssertionError("network fallback")), \
                    patch("src.jade_runtime.web_search.build_web_search_service", side_effect=AssertionError("fallback")), \
                    patch("builtins.input", side_effect=["Bonjour Jade", "/exit"]):
                await main.console(live=True, providers=RuntimeProviders(chat=lambda _: chat, web=unavailable))
        self.assertEqual(len(chat.calls), 1)
        self.assertEqual(chat.closed, 1)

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
        with patch.object(main.Settings, "load", return_value=Settings(memory_enabled=False, memory_curator_enabled=False)):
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

    async def test_scope_rejects_mixed_lifecycle_ownership(self):
        for managed in (True, False):
            adapter = FakeChat()
            async with AsyncExitStack() as stack:
                scope = ProviderScope(stack)
                scope.construct("first", lambda: adapter, ("complete",),
                                register_close=managed)
                with self.assertRaisesRegex(ValueError, "lifecycle ownership"):
                    scope.construct("second", lambda: adapter, ("complete",),
                                    register_close=not managed)
            self.assertEqual(adapter.closed, int(managed))

    async def test_scope_exclusive_release_never_closes_shared_adapters(self):
        exclusive, shared = FakeChat(), FakeChat()
        async with AsyncExitStack() as stack:
            scope = ProviderScope(stack)
            scope.construct("chat", lambda: shared, ("complete",))
            with self.assertRaisesRegex(ValueError, "lifecycle ownership"):
                scope.construct("renderer", lambda: shared, ("complete",), exclusive=True)
            with self.assertRaisesRegex(ValueError, "not exclusively"):
                await scope.release(shared)
            scope.construct("renderer", lambda: exclusive, ("complete",), exclusive=True)
            with self.assertRaisesRegex(ValueError, "lifecycle ownership"):
                scope.construct("alias", lambda: exclusive, ("complete",))
            await scope.release(exclusive)
            await scope.release(exclusive)
            self.assertEqual(exclusive.closed, 1)
            self.assertEqual(shared.closed, 0)
        self.assertEqual(exclusive.closed, 1)
        self.assertEqual(shared.closed, 1)

    async def test_optional_renderer_start_failure_preserves_dialogue(self):
        import main

        class BrokenRenderer:
            def __init__(self):
                self.started = self.closed = 0
            async def start(self):
                self.started += 1
                raise OSError("private diagnostic")
            async def close(self):
                self.closed += 1
            def observer(self, source):
                raise AssertionError("renderer not started")
            def set_intent(self, label):
                raise AssertionError("renderer not started")

        settings = Settings(memory_enabled=False, memory_curator_enabled=False, web_enabled=False)
        for explicit in (True, False):
            renderer = BrokenRenderer()

            class Chat(FakeChat):
                async def complete(self, messages):
                    if renderer.closed != 1:
                        raise AssertionError("renderer must be released before dialogue")
                    return await super().complete(messages)

            chat = Chat()
            components = RuntimeComponents(renderer=(lambda **_: renderer) if explicit else None)
            native = (AssertionError("implicit renderer fallback") if explicit
                      else None)
            with patch.object(main.Settings, "load", return_value=settings), \
                    patch.object(main, "OpenAIServices", side_effect=AssertionError("network fallback")), \
                    patch.object(main, "load_prompt", return_value="Tu es Jade."), \
                    patch("src.jade_runtime.avatar.Avatar", return_value=renderer, side_effect=native), \
                    patch("builtins.input", side_effect=["Bonjour Jade", "/exit"]):
                with self.assertLogs("jade.main", level="WARNING") as logged:
                    await main.console(live=True, avatar=True, providers=RuntimeProviders(
                        chat=lambda _: chat, components=components))
            self.assertEqual(renderer.started, 1)
            self.assertEqual(renderer.closed, 1)
            self.assertEqual(len(chat.calls), 1)
            self.assertEqual(chat.closed, 1)
            self.assertNotIn("private diagnostic", "\n".join(logged.output))

    async def test_intent_aware_speech_and_explicit_search(self):
        from dataclasses import replace
        with tempfile.TemporaryDirectory() as tmp:
            speech = FakeSpeech()
            output = SpeechOutput(speech, AudioOutput("none"), Path(tmp) / "subtitle.txt",
                                  adapter_mode=True)
            await output.speak(Reply(Incoming("console", "test", "Bonjour"), "Salut",
                                     intent="excited"))
            self.assertEqual(speech.intents, ["excited"])
            search = FakeSearch()
            settings = replace(Settings(), web_enabled=True, web_log_dir=tmp, web_max_per_turn=2)
            settings.validate(require_web_key=False)
            with self.assertRaisesRegex(ValueError, "TAVILY_API_KEY"):
                settings.validate()
            service = build_web_search_service(settings, provider=search)
            self.assertIs(service.provider, search)
            self.assertEqual(search.calls, 0)
            invoke = service.for_turn(Incoming("console", "test", "Recherche"), 1)
            payload = '{"query":"test","reason":"test"}'
            self.assertEqual((await invoke(payload))["status"], "ok")
            search.fail = True
            self.assertTrue((await invoke(payload))["reused"])
            self.assertEqual(search.calls, 1)
            other = '{"query":"autre recherche","reason":"test échec"}'
            self.assertEqual((await invoke(other))["status"], "indisponible")
            # Failed attempts count toward the ceiling and are never cached.
            self.assertEqual((await invoke(other))["status"], "limite_atteinte")
            self.assertEqual(search.calls, 2)
            self.assertIsNone(build_web_search_service(replace(settings, web_enabled=False),
                                                        provider=search))

    async def test_live_namespace_separates_provider_ids_and_spend(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            settings = Settings(live=LiveConfig(usage_db_path=str(root / "usage.sqlite3"),
                session_db_path=str(root / "sessions.sqlite3")))
            selection = RuntimeProviders(chat=lambda _: FakeChat(), mobile_live=lambda _: object(),
                                         live_namespace="offline-test")
            selection.validate(speech_required=False, web_required=False)
            isolated = selection.isolate_live_state(settings)
            self.assertEqual(Path(isolated.live.usage_db_path).parent,
                             root / "jade-provider-offline-test")
            self.assertNotEqual(isolated.live.session_db_path, settings.live.session_db_path)
            selection.validate_spend_path(isolated,
                Path(isolated.live.usage_db_path).with_name("spend.sqlite3"))
            with self.assertRaisesRegex(ValueError, "namespace"):
                selection.validate_spend_path(isolated, root / "spend.sqlite3")
            with self.assertRaisesRegex(ValueError, "namespace"):
                RuntimeProviders(chat=lambda _: FakeChat(), mobile_live=lambda _: object()
                    ).validate(speech_required=False, web_required=False)

    async def test_discord_live_explicit_adapter_without_openai_key(self):
        from src.jade_runtime.dialogue import Dialogue
        from src.jade_runtime.orchestrator import Runtime
        from src.jade_runtime.discord_live import create_discord_live
        class DiscordProvider:
            def __bool__(self):
                return False
            async def open(self, config):
                raise AssertionError("must not open on startup")
            async def reconcile_close(self, session_id):
                raise AssertionError("fresh isolated state must not reconcile old IDs")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            settings = Settings(discord_enabled=True, live=LiveConfig(
                usage_db_path=str(root / "usage.sqlite3"),
                session_db_path=str(root / "sessions.sqlite3")))
            provider = DiscordProvider()
            async def on_reply(reply):
                pass
            runtime = Runtime(Dialogue(FakeChat(), "Tu es Jade."), on_reply)
            with patch("src.jade_runtime.discord_live.DiscordLiveProvider",
                       side_effect=AssertionError("implicit provider fallback")):
                adapter = await create_discord_live(object(), runtime, settings, object(),
                    provider=provider, provider_authorized=True)
                self.assertIsNotNone(adapter)
                self.assertIs(adapter.provider, provider)
                await adapter.shutdown()

    async def test_pcm_activity_is_shared_and_failure_never_admits_live(self):
        from src.jade_runtime.voice_turns import PcmTurnSegmenter
        from src.jade_runtime.discord_live import DiscordLiveAdapter
        class Activity:
            fail = False
            def rms(self, data):
                if self.fail:
                    raise RuntimeError("unavailable")
                return 1200
            def voiced(self, data, threshold):
                if self.fail:
                    raise RuntimeError("unavailable")
                return True
        activity = Activity()
        segmenter = PcmTurnSegmenter(activity_detector=activity)
        segmenter.feed("1", bytes(3840), now=1)
        self.assertIn("1", segmenter.active_users)
        adapter = DiscordLiveAdapter(SimpleNamespace(activity_detector=activity, threshold=550),
            None, None, None, None, None)
        self.assertTrue(adapter._is_voiced(bytes(3840)))
        activity.fail = True
        self.assertFalse(adapter._is_voiced(bytes(3840)))
        with self.assertRaisesRegex(ValueError, "activity unavailable"):
            segmenter.feed("1", bytes(3840), now=2)
        self.assertNotIn("1", segmenter.active_users)


    async def test_memory_adapter_and_renderer_preserve_canonical_identity(self):
        import main
        from src.jade_runtime.memory_store import MemoryStore
        from src.jade_runtime.cognitive_identity import CognitiveIdentity
        from src.jade_runtime.provider_contracts import MEMORY_METHODS

        class StoreProxy:
            # Delegate ALL authorization and transaction semantics; this is a
            # substitution test, not a second storage engine.
            def __init__(self, path):
                self.delegate = MemoryStore(path)
                self.path = self.delegate.path
                self.closed = 0
            def __getattr__(self, name):
                return getattr(self.delegate, name)
            def close(self):
                self.closed += 1

        class Renderer:
            def __init__(self):
                self.started = self.closed = 0
                self.intents = []
            async def start(self):
                self.started += 1
                return self
            async def close(self):
                self.closed += 1
            def set_intent(self, label):
                self.intents.append(label)
            def observer(self, source):
                return lambda event, data: None

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.sqlite3"
            canonical = MemoryStore(path)
            owner, other = ("microphone", "goldaj"), ("discord", "1234")
            canonical.enable(owner)
            canonical.enable(other)
            identity = CognitiveIdentity(canonical, "Jade persistante.")
            version = identity.snapshot().version
            chat = FakeChat()
            renderer = Renderer()
            proxy = StoreProxy(path)
            self.assertTrue(all(callable(getattr(proxy, method, None)) for method in MEMORY_METHODS))
            self.assertFalse(proxy.is_goldaj(other))
            self.assertEqual(proxy.put_requested_ordinary(other, scope="person",
                                                            summary="Non autorisé."), "inactive")
            self.assertFalse(proxy.search_global(query="autorisé")["items"])
            with self.assertRaisesRegex(ValueError, "configured private SQLite path"):
                RuntimeComponents.validate_memory_path(proxy, Path(tmp) / "other.sqlite3")
            settings = Settings(memory_enabled=True, memory_curator_enabled=False,
                                memory_db_path=str(path), web_enabled=False)
            selection = RuntimeProviders(chat=lambda _: chat, components=RuntimeComponents(
                memory=lambda selected: proxy, renderer=lambda **kwargs: renderer))
            with patch.object(main.Settings, "load", return_value=settings), \
                    patch.object(main, "load_prompt", return_value="Jade persistante."), \
                    patch.object(main, "OpenAIServices", side_effect=AssertionError("network fallback")), \
                    patch("src.jade_runtime.avatar.Avatar", side_effect=AssertionError("real renderer")), \
                    patch("builtins.input", side_effect=["Bonjour Jade", "/exit"]):
                await main.console(live=True, avatar=True, providers=selection)
            self.assertEqual(renderer.started, 1)
            self.assertEqual(renderer.closed, 1)
            self.assertEqual(renderer.intents, ["neutral"])
            self.assertEqual(proxy.closed, 1)
            self.assertEqual(CognitiveIdentity(MemoryStore(path), "Jade persistante.").snapshot().version,
                             version)
            self.assertIn("Jade persistante.", chat.calls[0][0]["content"])

    async def test_local_gateway_replacement_and_no_implicit_fallback(self):
        import asyncio
        import main

        class LocalGateway:
            def __init__(self, runtime, *, token, port):
                self.runtime = runtime
                self.delivered = []
                self.closed = 0
            def deliver(self, reply):
                # Equivalent test-only projection of the native local route.
                if reply.source.platform == "local_http":
                    self.delivered.append(reply.text)
            async def serve_forever(self):
                await self.runtime.submit(Incoming("local_http", "local", "Test du canal",
                                                    force_reply=True))
                await self.runtime.idle()
                raise main._RunnerStopRequested()
            async def close(self):
                self.closed += 1

        chat = FakeChat()
        gateways = []
        def factory(*args, **kwargs):
            result = LocalGateway(*args, **kwargs)
            gateways.append(result)
            return result
        settings = Settings(memory_enabled=False, memory_curator_enabled=False,
                            http_enabled=True, http_token="x" * 40)
        selection = RuntimeProviders(chat=lambda _: chat, components=RuntimeComponents(local_http=factory))
        with patch.object(main.Settings, "load", return_value=settings), \
                patch.object(main, "load_prompt", return_value="Jade."), \
                patch("src.jade_runtime.local_http.LocalHTTP", side_effect=AssertionError("real listener")):
            await main.console(live=True, http=True, providers=selection)
        self.assertEqual(len(gateways), 1)
        self.assertEqual(gateways[0].delivered, ["Réponse locale."])
        self.assertEqual(gateways[0].closed, 1)
        self.assertEqual(chat.closed, 1)
        broken = RuntimeProviders(chat=lambda _: FakeChat(), components=RuntimeComponents(local_http=lambda *a, **k: object()))
        with patch.object(main.Settings, "load", return_value=settings), \
                patch.object(main, "load_prompt", return_value="Jade."), \
                patch("src.jade_runtime.local_http.LocalHTTP", side_effect=AssertionError("real listener")):
            with self.assertRaisesRegex(ValueError, "missing required capabilities"):
                await main.console(live=True, http=True, providers=broken)

    async def test_invalid_renderer_contract_closes_and_never_starts_dialogue(self):
        import main

        class InvalidRenderer:
            closed = 0

            async def start(self):
                return self

            async def close(self):
                self.closed += 1

            def set_intent(self, label):
                raise AssertionError("invalid renderer must not receive intent")

            def observer(self, source):
                return None

        renderer = InvalidRenderer()
        chat = FakeChat()
        settings = Settings(memory_enabled=False, memory_curator_enabled=False)
        selection = RuntimeProviders(chat=lambda _: chat, components=RuntimeComponents(
            renderer=lambda **kwargs: renderer))
        with patch.object(main.Settings, "load", return_value=settings), \
                patch.object(main, "load_prompt", return_value="Jade."), \
                patch.object(main, "OpenAIServices", side_effect=AssertionError("network fallback")), \
                patch("src.jade_runtime.avatar.Avatar", side_effect=AssertionError("real renderer")), \
                patch("builtins.input", side_effect=AssertionError("dialogue must not start")):
            with self.assertRaisesRegex(ValueError, "playback observer"):
                await main.console(live=True, avatar=True, providers=selection)
        self.assertEqual(renderer.closed, 1)
        self.assertEqual(chat.closed, 1)
        self.assertEqual(chat.calls, [])
