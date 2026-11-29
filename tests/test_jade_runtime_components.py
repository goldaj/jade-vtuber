"""DEV-082 explicit component wiring: synthetic inputs, no network/capture."""
import asyncio
from contextlib import AsyncExitStack
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import main
from src.jade_runtime.config import Settings
from src.jade_runtime.messages import Incoming
from src.jade_runtime.runtime_providers import RuntimeComponents, RuntimeProviders, ProviderScope


class Chat:
    def __init__(self):
        self.calls = []
        self.closed = 0

    async def complete(self, messages):
        self.calls.append(messages)
        return "[INTENT:excited] Réponse de test."

    async def close(self):
        self.closed += 1


class STT:
    def __init__(self):
        self.calls = 0
        self.closed = 0

    async def transcribe_wav(self, audio):
        self.calls += 1
        return "Transcription fictive."

    async def close(self):
        self.closed += 1


class TTS:
    def __init__(self):
        self.intents = []
        self.closed = 0

    async def synthesize_speech(self, text, *, intent="neutral"):
        self.intents.append(intent)
        return SimpleNamespace(audio=b"synthetic audio", transcript=text)

    async def close(self):
        self.closed += 1


class ComponentTests(unittest.IsolatedAsyncioTestCase):
    async def test_independent_speech_adapters(self):
        stt, tts = STT(), TTS()
        selection = RuntimeProviders(chat=lambda _: Chat(), stt=lambda _: stt, tts=lambda _: tts)
        selection.validate(speech_required=True, web_required=False)
        async with AsyncExitStack() as stack:
            pair = ProviderScope(stack).speech_for(selection, Settings())
            self.assertEqual(await pair.transcribe_wav(b"test"), "Transcription fictive.")
            self.assertEqual((await pair.synthesize_speech("texte", intent="excited")).transcript, "texte")
            self.assertFalse(pair.supports_streaming)
            self.assertIsNone(pair.stream_speech_pcm("texte"))
        self.assertEqual(stt.calls, 1)
        self.assertEqual(tts.intents, ["excited"])
        self.assertEqual((stt.closed, tts.closed), (1, 1))
        with self.assertRaisesRegex(ValueError, "both explicit STT and TTS"):
            RuntimeProviders(chat=lambda _: Chat(), stt=lambda _: stt).validate(
                speech_required=True, web_required=False)
        with self.assertRaisesRegex(ValueError, "combined speech factory OR"):
            RuntimeProviders(chat=lambda _: Chat(), speech=lambda _: object(),
                stt=lambda _: stt, tts=lambda _: tts).validate(speech_required=True, web_required=False)

    async def test_pair_respects_explicit_pcm_opt_in(self):
        from src.jade_runtime.runtime_providers import SpeechPair

        class OptionalTTS(TTS):
            supports_streaming = False
            calls = 0

            def stream_speech_pcm(self, text, *, intent="neutral"):
                self.calls += 1
                async def chunks():
                    yield b"\x00\x00"
                return chunks()

        tts = OptionalTTS()
        pair = SpeechPair(STT(), tts)
        for flag in (False, None, 1, "true"):
            tts.supports_streaming = flag
            self.assertFalse(pair.supports_streaming)
            self.assertIsNone(pair.stream_speech_pcm("test"))
        self.assertEqual(tts.calls, 0)
        tts.supports_streaming = True
        self.assertTrue(pair.supports_streaming)
        self.assertEqual([frame async for frame in pair.stream_speech_pcm("test")], [b"\x00\x00"])
        self.assertEqual(tts.calls, 1)

    async def test_explicit_pcm_declared_but_no_iterator_never_retries(self):
        from src.jade_runtime.provider_contracts import explicit_pcm_factory
        from src.jade_runtime.mobile_audio_stream import speech_events
        class Broken(TTS):
            supports_streaming = True
            streams = 0
            def stream_speech_pcm(self, text, *, intent="neutral"):
                self.streams += 1
                return None
        adapter = Broken()
        factory = explicit_pcm_factory(adapter)
        with self.assertRaisesRegex(ValueError, "invalid explicit PCM iterator"):
            factory("test")
        with self.assertRaisesRegex(ValueError, "invalid explicit PCM iterator"):
            async for _ in speech_events(adapter, "test", "neutral", adapter_mode=True):
                self.fail("unexpected audio output")
        self.assertEqual(adapter.streams, 2)
        self.assertEqual(adapter.intents, [])

    async def test_twitch_and_discord_injected_text_routes(self):
        class TextTransport:
            def __init__(self, platform, accept):
                self.platform, self.accept = platform, accept
                self.sent = []
                self.closed = 0

            async def connect_forever(self):
                work = await self.accept(Incoming(self.platform, "Compte fictif", "Question de test",
                    channel="42", message_id="fixture", account_id="1234",
                    force_reply=True, private_channel=self.platform == "discord"))
                await asyncio.wait_for(work.finished, timeout=5)
                raise main._RunnerStopRequested()

            async def send_chat(self, *args, **kwargs):
                self.sent.append((args, kwargs))
                return True

            async def close(self):
                self.closed += 1

        class Renderer:
            def __init__(self):
                self.attempted = 0
            async def start(self):
                return self
            async def close(self):
                pass
            def observer(self, source):
                return lambda *args: None
            def set_intent(self, label):
                self.attempted += 1
                raise OSError("synthetic rendering failure")

        for platform in ("twitch", "discord"):
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                chat = Chat()
                created = []
                def twitch_factory(*, on_message, **kwargs):
                    result = TextTransport("twitch", on_message)
                    created.append(result)
                    return result
                def discord_factory(token, accept, **kwargs):
                    result = TextTransport("discord", accept)
                    created.append(result)
                    return result
                settings = Settings(
                    memory_enabled=False, memory_curator_enabled=False,
                    memory_db_path=str(root / "memory.sqlite3"),
                    document_dir=str(root / "documents"),
                    twitch_enabled=platform == "twitch", twitch_send=platform == "twitch", twitch_voice_reply=False,
                    twitch_oauth="synthetic", twitch_login="fixture", channel="fixture",
                    discord_enabled=True, discord_token="synthetic")
                renderer = Renderer()
                selection = RuntimeProviders(chat=lambda _: chat, components=RuntimeComponents(
                    twitch=twitch_factory, discord=discord_factory,
                    renderer=lambda **kwargs: renderer))
                with patch.object(main.Settings, "load", return_value=settings), \
                        patch.object(main, "load_prompt", return_value="Jade."), \
                        patch.object(main, "validate_twitch_token", side_effect=AssertionError("real Twitch")), \
                        patch("src.jade_runtime.twitch_irc.TwitchIRC", side_effect=AssertionError("real Twitch")), \
                        patch("src.jade_runtime.discord_text.DiscordText", side_effect=AssertionError("real Discord")), \
                        patch.object(main, "OpenAIServices", side_effect=AssertionError("real LLM")):
                    await main.console(live=True, twitch=platform == "twitch", discord=platform == "discord",
                                       avatar=True, providers=selection)
                # A private Discord DM must not reach the public PC renderer.
                # Twitch still exercises optional renderer failure isolation.
                self.assertEqual(renderer.attempted, 0 if platform == "discord" else 1)
                self.assertEqual(len(created), 1)
                self.assertEqual(created[0].closed, 1)
                self.assertEqual(chat.closed, 1)
                expected = ("Réponse de test.",) if platform == "twitch" else ("42", "Réponse de test.")
                self.assertEqual(created[0].sent[0][0], expected)
                if platform == "discord":
                    self.assertEqual(created[0].sent[0][1]["source_message_id"], "fixture")
                self.assertEqual(len(created[0].sent), 1)

    async def test_mobile_gateway_and_independent_voice_adapters(self):
        class Gateway:
            def __init__(self, runtime, services, **kwargs):
                self.runtime, self.services = runtime, services
                self.delivered = []
                self.closed = 0
                self.kwargs = kwargs
            def deliver(self, reply):
                if reply.source.platform == "mobile":
                    self.delivered.append(reply)
            async def serve_forever(self):
                text = await self.services.transcribe_wav(b"synthetic")
                work = await self.runtime.submit(Incoming("mobile", "Goldaj", text,
                    channel="thread_fixture", input_modality="voice", force_reply=True))
                await asyncio.wait_for(work.finished, timeout=5)
                reply = self.delivered[0]
                await self.services.synthesize_speech(reply.text, intent=reply.intent)
                raise main._RunnerStopRequested()
            async def close(self):
                self.closed += 1

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            chat, stt, tts = Chat(), STT(), TTS()
            created = []
            def factory(*args, **kwargs):
                result = Gateway(*args, **kwargs)
                created.append(result)
                return result
            settings = Settings(memory_enabled=False, memory_curator_enabled=False,
                memory_db_path=str(root / "memory.sqlite3"), document_dir=str(root / "documents"),
                mobile_enabled=True, mobile_token="x"*40, mobile_owner_login="fixture@example.invalid",
                mobile_public_origin="https://fixture.ts.net", billing_admin_key="synthetic")
            def paused_vision(_settings):
                raise AssertionError("paused vision factory must never be constructed")
            selection = RuntimeProviders(chat=lambda _: chat, stt=lambda _: stt, tts=lambda _: tts,
                                         vision=paused_vision,
                                         components=RuntimeComponents(mobile=factory))
            with patch.object(main.Settings, "load", return_value=settings), \
                    patch.object(main, "load_prompt", return_value="Jade."), \
                    patch("src.jade_runtime.mobile_gateway.MobileGateway", side_effect=AssertionError("real gateway")), \
                    patch("src.jade_runtime.live_runtime.create_mobile_live", side_effect=AssertionError("real Live")), \
                    patch.object(main, "OpenAIServices", side_effect=AssertionError("real LLM")):
                await main.console(live=True, mobile=True, providers=selection)
            self.assertEqual(len(created), 1)
            gateway = created[0]
            self.assertIsNone(gateway.kwargs["live_manager"])
            self.assertNotIn("vision", gateway.kwargs)
            self.assertEqual(gateway.kwargs["billing_admin_key"], "")
            self.assertEqual(gateway.delivered[0].text, "Réponse de test.")
            self.assertEqual(gateway.closed, 1)
            self.assertEqual(stt.calls, 1)
            self.assertEqual(tts.intents, ["excited"])
            self.assertEqual((chat.closed, stt.closed, tts.closed), (1, 1, 1))

    async def test_microphone_and_hotkey_context_lifecycle(self):
        class Microphone:
            def __init__(self, services, runtime, **kwargs):
                self.services, self.runtime = services, runtime
                self.closed = 0
            async def loop(self):
                text = await self.services.transcribe_wav(b"synthetic")
                work = await self.runtime.submit(Incoming("microphone", "Goldaj", text, force_reply=True))
                await asyncio.wait_for(work.finished, timeout=5)
                raise main._RunnerStopRequested()
            async def close(self):
                self.closed += 1

        class Hotkeys:
            entered = exited = 0
            async def __aenter__(self):
                self.entered += 1
                return self
            async def __aexit__(self, *args):
                self.exited += 1
            async def trigger_hotkey(self, hotkey):
                return True

        chat, stt, tts, hotkeys = Chat(), STT(), TTS(), Hotkeys()
        microphones = []
        def factory(*args, **kwargs):
            result = Microphone(*args, **kwargs)
            microphones.append(result)
            return result
        settings = Settings(memory_enabled=False, memory_curator_enabled=False,
                            vts_enabled=True, vts_token="synthetic")
        selection = RuntimeProviders(chat=lambda _: chat, stt=lambda _: stt, tts=lambda _: tts,
            components=RuntimeComponents(microphone=factory, hotkeys=lambda *args, **kwargs: hotkeys))
        with patch.object(main.Settings, "load", return_value=settings), \
                patch.object(main, "load_prompt", return_value="Jade."), \
                patch.object(main, "VoiceInput", side_effect=AssertionError("real microphone")), \
                patch("src.jade_runtime.vtube_studio.VTubeStudio", side_effect=AssertionError("real hotkeys")):
            await main.console(live=True, mic=True, vts=True, providers=selection)
        self.assertEqual(stt.calls, 1)
        self.assertEqual(tts.intents, [])
        self.assertEqual((hotkeys.entered, hotkeys.exited), (1, 1))
        self.assertEqual(microphones[0].closed, 1)
        self.assertEqual((chat.closed, stt.closed, tts.closed), (1, 1, 1))

    async def test_spend_adapter_keeps_monthly_guard(self):
        from datetime import datetime, timezone
        from src.jade_runtime.live_config import LiveConfig
        from src.jade_runtime.discord_live_policy import DiscordLiveSpendPolicy

        now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        class Collector:
            spent = "39.99"
            calls = 0
            closed = 0
            def __init__(self, settings):
                self.db_path = Path(settings.live.usage_db_path).with_name("spend.sqlite3")
            async def collect(self):
                self.calls += 1
                return {"month": "2026-11", "spent_eur": self.spent, "coverage": "bounded",
                        "checked_at": now.isoformat(), "complete_through": now.isoformat(),
                        "sources": {"openai": {"amounts": {"USD": self.spent}}},
                        "fx": {"rates": {"USD": "1"}}}
            async def close(self):
                self.closed += 1

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            settings = Settings(live=LiveConfig(usage_db_path=str(root / "usage.sqlite3")))
            selection = RuntimeProviders(chat=lambda _: Chat(), discord_live=lambda _: object(),
                                         spend=Collector, live_namespace="offline-spend")
            selection.validate(speech_required=False, web_required=False)
            isolated = selection.isolate_live_state(settings)
            async with AsyncExitStack() as stack:
                collector = ProviderScope(stack).make("spend", selection.spend, isolated, ("collect",))
                selection.validate_spend_path(isolated, collector.db_path)
                policy = DiscordLiveSpendPolicy(collector, now=lambda: now)
                try:
                    await policy.refresh()
                    self.assertTrue((await policy.decision())["allow_live"])
                    collector.spent = "40"
                    await policy.refresh()
                    decision = await policy.decision()
                    self.assertFalse(decision["allow_live"])
                    self.assertEqual(decision["threshold_eur"], "40")
                finally:
                    await policy.close()
            self.assertEqual(collector.closed, 1)



    async def test_injected_gateways_never_receive_another_routes_reply(self):
        class Gateway:
            def __init__(self, runtime, *, platform):
                self.runtime, self.platform = runtime, platform
                self.delivered = []
                self.closed = 0

            def deliver(self, reply):
                # Deliberately no local platform filtering: test composition.
                self.delivered.append(reply.source.platform)

            async def serve_forever(self):
                if self.platform == "local_http":
                    await asyncio.Event().wait()
                else:
                    for platform in ("mobile", "local_http"):
                        work = await self.runtime.submit(Incoming(platform, "Goldaj",
                            "Message de test", channel="thread_fixture",
                            force_reply=True))
                        await asyncio.wait_for(work.finished, timeout=5)
                    raise main._RunnerStopRequested()

            async def close(self):
                self.closed += 1

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gateways = {}
            def local(runtime, **kwargs):
                gateways["local_http"] = Gateway(runtime, platform="local_http")
                return gateways["local_http"]
            def mobile(runtime, services, **kwargs):
                gateways["mobile"] = Gateway(runtime, platform="mobile")
                return gateways["mobile"]
            settings = Settings(memory_enabled=False, memory_curator_enabled=False,
                memory_db_path=str(root / "memory.sqlite3"), document_dir=str(root / "documents"),
                http_enabled=True, http_token="x"*40,
                mobile_enabled=True, mobile_token="y"*40, mobile_owner_login="fixture@example.invalid",
                mobile_public_origin="https://fixture.ts.net")
            selection = RuntimeProviders(chat=lambda _: Chat(), stt=lambda _: STT(),
                tts=lambda _: TTS(), components=RuntimeComponents(local_http=local, mobile=mobile))
            with patch.object(main.Settings, "load", return_value=settings), \
                    patch.object(main, "load_prompt", return_value="Jade."), \
                    patch("src.jade_runtime.local_http.LocalHTTP", side_effect=AssertionError("real listener")), \
                    patch("src.jade_runtime.mobile_gateway.MobileGateway", side_effect=AssertionError("real gateway")), \
                    patch.object(main, "OpenAIServices", side_effect=AssertionError("real LLM")):
                await main.console(live=True, http=True, mobile=True, providers=selection)
            for platform in ("mobile", "local_http"):
                self.assertEqual(gateways[platform].delivered, [platform])
                self.assertEqual(gateways[platform].closed, 1)
