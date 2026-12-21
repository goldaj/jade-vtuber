"""Jade runtime: live persistent memory on by default, offline demo isolated."""
import argparse
import asyncio
import logging
import os
import sqlite3
from contextlib import AsyncExitStack
from pathlib import Path

from src.jade_runtime.assets import load_prompt
from src.jade_runtime.config import Settings
from src.jade_runtime.discord_config import selected_discord_channels
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming
from src.jade_runtime.openai_services import OpenAIServices
from src.jade_runtime.runtime_providers import RuntimeProviders, ProviderScope, RuntimeComponents
from src.jade_runtime.orchestrator import Runtime
from src.jade_runtime.turn_logging import enable_console_logs, observe_delivery
from src.jade_runtime.output_router import OutputRouter
from src.jade_runtime.session_logging import start_session_logging, event, summary
from src.jade_runtime.output import AudioOutput, SpeechOutput
from src.jade_runtime.speech_limits import classic_turn_seconds
from src.jade_runtime.twitch_token import validate_twitch_token
from src.jade_runtime.voice_pipeline import VoiceInput
from src.utility.private_config import environ

LOG = logging.getLogger("jade.main")


class _RunnerStopRequested(Exception):
    """Private request to stop a PyCharm child, without exiting its Run tab."""


async def _watch_runner_stop(path: str) -> None:
    """Only enabled for the child launched by PyCharm's remote manager."""
    while not Path(path).is_file():
        await asyncio.sleep(0.25)
    raise _RunnerStopRequested()


class DemoChat:
    async def complete(self, messages):
        return "Mode démo : " + messages[-1]["content"].split(": ", 1)[-1][:120]


async def console(*, live=False, voice=False, mic=False, twitch=False,
                  discord=False, vts=False, discord_voice=False, http=False,
                  avatar=False, mobile=False, all_channels=False,
                  providers: RuntimeProviders | None = None):
    config = Settings.load() if providers is None else Settings.load(require_web_key=False)
    if providers is None:
        config.validate()
    else:
        config.validate(require_web_key=False)
    discord, discord_voice = selected_discord_channels(
        config.discord_enabled, discord, discord_voice)
    enable_console_logs(enable_latency=config.latency_logging)
    summary("runtime_configuration", live=live, discord=discord, discord_voice=discord_voice,
            mobile=mobile, microphone=mic, twitch=twitch, memory=config.memory_enabled,
            web_search=bool(live and config.web_enabled),
            web_provider=("explicit" if providers is not None else config.web_provider) if config.web_enabled else None,
            early_voice=config.early_voice, llm_model=config.model,
            max_completion_tokens=config.max_completion_tokens)
    event("runtime_configuration", live=live, discord=discord, discord_voice=discord_voice,
          mobile=mobile, microphone=mic, twitch=twitch, memory=config.memory_enabled,
          web_search=bool(live and config.web_enabled),
          web_provider=("explicit" if providers is not None else config.web_provider) if config.web_enabled else None,
          memory_curator=config.memory_curator_enabled,
          early_voice=config.early_voice, llm_model=config.model,
          reasoning_effort=config.reasoning_effort, tts_model=config.tts_model,
          max_completion_tokens=config.max_completion_tokens)
    if (voice or mic or twitch or discord or vts or discord_voice or http or mobile) and not live:
        raise ValueError("external services require --live; demo never bills OpenAI")
    twitch_voice = bool(twitch and config.twitch_voice_reply)
    if twitch_voice:
        voice = True
        if config.audio_output != "ffplay":
            raise ValueError("Twitch oral requires JADE_AUDIO_OUTPUT=ffplay; no silent IRC fallback")
    twitch_text_enabled = config.twitch_send and not twitch_voice
    speech_required = voice or mic or mobile or discord_voice
    if providers is not None:
        if not live:
            raise ValueError("explicit providers require live runtime; demo remains offline")
        providers.validate(speech_required=speech_required, web_required=config.web_enabled)
        config = providers.isolate_live_state(config)
    elif live:
        config.require_openai()
    if voice and config.audio_output == "none" and not discord_voice:
        raise ValueError("set JADE_AUDIO_OUTPUT=ffplay before enabling billed TTS")
    if all_channels and not twitch_voice and not config.twitch_send:
        raise ValueError("JADE_TWITCH_SEND=1 is required so Twitch can reply in all-channel mode")
    if all_channels and config.audio_output != "ffplay":
        raise ValueError("JADE_AUDIO_OUTPUT=ffplay is required for private local microphone replies")
    if twitch and not config.twitch_enabled:
        raise ValueError("set JADE_TWITCH_ENABLED=1 to allow Twitch connection")
    if discord and (not config.discord_token or config.discord_token == "example"):
        raise ValueError("Discord token required")
    if discord_voice and not (discord and voice and config.discord_voice_channel > 0):
        raise ValueError("voice receive requires --discord --voice and an initial voice channel")
    if http and not config.http_enabled:
        raise ValueError("set JADE_HTTP_ENABLED=1 and private JADE_HTTP_TOKEN")
    if mobile and not config.mobile_enabled:
        raise ValueError("set JADE_MOBILE_ENABLED=1 and private JADE_MOBILE_TOKEN")
    if vts and not config.vts_enabled:
        raise ValueError("set JADE_VTS_ENABLED=1 and provide the local token")
    components = providers.components if providers is not None else RuntimeComponents()
    if twitch and components.twitch is not None and config.twitch_auto_refresh:
        raise ValueError("explicit Twitch transport does not support native credential rotation")
    trading_url = environ("JADE_TRADING_DASHBOARD_URL", "").strip().rstrip("/").lower() if live else ""
    from src.jade_runtime.disclosure import configure_disclosure
    configure_disclosure(config, private_values=(trading_url,))
    prompt = load_prompt(Path(__file__).parent)
    if voice or mic:
        from src.jade_runtime.microphone import AudioCoordinator
        audio_gate = AudioCoordinator()
    else:
        audio_gate = None
    twitch_client = None
    twitch_manager = None
    discord_client = None
    vts_client = None
    discord_voice_bridge = None
    local_api = None
    mobile_gateway = None
    live_manager = None
    discord_live_policy = None
    stream_control = None
    reminders = None
    shutdown_deadline = None

    async with AsyncExitStack() as scopes:
        provider_scope = ProviderScope(scopes)
        if providers is not None:
            chat = provider_scope.registered("chat", providers.chat, config)
            voice_services = provider_scope.speech_for(providers, config) if speech_required else None
        else:
            chat = OpenAIServices(config) if live else DemoChat()
            voice_services = chat
            if live:
                scopes.push_async_callback(chat.close if callable(getattr(chat, 'close', None))
                                           else chat.client.close)
        if live:
            from src.jade_runtime.context_budget import load_counter
            await asyncio.to_thread(load_counter)
        dialogue = Dialogue(chat, prompt, bot_name=config.bot_name,
                            max_messages=config.max_history_messages,
                            random_reply_rate=config.reply_probability,
                            selective_context=bool(live and config.selective_context_enabled))
        memory = None
        if config.memory_enabled and live:
            from src.jade_runtime.memory_store import MemoryStore
            from src.jade_runtime.memory_service import MemoryService
            memory_path = Path(config.memory_db_path).expanduser()
            if components.memory is None:
                store = MemoryStore(memory_path)
            else:
                store = provider_scope.registered("memory", components.memory, memory_path)
                components.validate_memory_path(store, memory_path)
            from src.jade_runtime.cognitive_identity import CognitiveIdentity
            dialogue.identity = CognitiveIdentity(store, prompt)
            bind_voice = getattr(type(voice_services), "bind_supervised_identity", None)
            if callable(bind_voice):
                bind_voice(voice_services, dialogue.identity)
            if mic or mobile:
                # Private microphone and authenticated mobile gateway are Goldaj.
                await asyncio.to_thread(store.enable, ("microphone", "goldaj"))
            memory = MemoryService(store, chat,
                                   curator_enabled=bool(config.memory_curator_enabled and live),
                                   curation_mode=("batch" if config.memory_batch_enabled else "single"))
            scopes.push_async_callback(memory.close)
            if str(environ("JADE_SEMANTIC_RECALL", "1")).lower() not in ("0", "false", "off"):
                memory.start_index()
            if mic or mobile:
                # No LLM request: authorized owner L1/L2 warm before first turn.
                await memory.prefetch_owner()

            # Retention is enforced even for a long-running, otherwise idle Jade.
            # MemoryStore already prunes once during initialization.
            async def memory_retention_loop():
                while True:
                    await asyncio.sleep(3600)
                    try:
                        await asyncio.to_thread(store.prune_expired)
                    except Exception:
                        LOG.warning("Periodic SQLite memory purge unavailable; no content logged")

            retention_task = asyncio.create_task(
                memory_retention_loop(), name="jade-memory-retention")

            async def stop_memory_retention():
                retention_task.cancel()
                try:
                    await retention_task
                except asyncio.CancelledError:
                    pass

            scopes.push_async_callback(stop_memory_retention)
        # Persistent, verified owner continuity. No background LLM or actions.
        cross_channel = None
        if memory is not None:
            try:
                from src.jade_runtime.cross_channel import CrossChannelContinuity
                cross_channel = CrossChannelContinuity(
                    memory.store, allowed_discord_channels=config.cross_channel_discord_targets,
                    send_discord=lambda target, text: (
                        discord_client.send_chat(target, text)
                        if discord_client is not None else asyncio.sleep(0, result=False)))
            except Exception:
                # Optional task continuity cannot prevent the existing dialogue,
                # memory and transport connectors from starting.
                LOG.warning("Optional cross-channel continuity unavailable")
        avatar_client = None
        avatar_observer = None
        if avatar:
            from src.jade_runtime.avatar import Avatar
            candidate = None
            try:
                factory = Avatar if components.renderer is None else components.renderer
                candidate = provider_scope.registered("renderer", factory, exclusive=True,
                    intent_enabled=config.avatar_intent_enabled)
                await candidate.start()
                avatar_observer = candidate.observer("local")
                if not callable(avatar_observer):
                    raise ValueError("renderer must provide a playback observer")
                avatar_client = candidate
            except (OSError, RuntimeError):
                # The renderer is optional; do not retry an explicit adapter
                # with another implementation or disable any conversational route.
                if candidate is not None:
                    try:
                        await provider_scope.release(candidate)
                    except (OSError, RuntimeError):
                        LOG.warning("Optional renderer cleanup failed")
                LOG.warning("Optional renderer unavailable; conversation preserved")
        player = AudioOutput(config.audio_output)
        if avatar_client is not None:
            player.playback_observer = avatar_observer
        speech_timeout = classic_turn_seconds(config.timeout_seconds)
        speech = (SpeechOutput(voice_services, player,
                               config.subtitle_path, audio_gate=audio_gate, strict_routes=True,
                               early_timeout_seconds=speech_timeout,
                               **({"adapter_mode": True} if providers is not None else {})) if voice else None)
        if vts:
            from src.jade_runtime.vtube_studio import VTubeStudio, _validate_url
            if components.hotkeys is None:
                hotkeys = VTubeStudio(config.vts_token, url=config.vts_url)
            else:
                _validate_url(config.vts_url)  # Keep the loopback-only boundary for explicit adapters.
                hotkeys = provider_scope.registered("hotkeys", components.hotkeys, config.vts_token,
                    url=config.vts_url, register_close=False)
            vts_client = await scopes.enter_async_context(hotkeys)

        vts_tasks = set()

        async def stop_vts_tasks():
            # Do not let a slow visual hotkey hold up a voice reply or shutdown.
            for task in tuple(vts_tasks):
                task.cancel()
            if vts_tasks:
                await asyncio.gather(*vts_tasks, return_exceptions=True)

        documents = None
        if live:
            from src.jade_runtime.documents import DocumentService
            documents = DocumentService(
                config.document_dir, memory_store=memory.store if memory else None,
                identity_db_path=config.memory_db_path,
                access_mode=config.document_access_mode,
                allowed_discord_ids=config.document_allowed_discord_ids)
            await documents.start()
            scopes.push_async_callback(documents.close)

        async def on_reply(reply):
            route = runtime.current_output_plan()
            if route is None or route.source != reply.source:
                raise PermissionError("missing or stale reply output plan")
            stream_binding = runtime.current_stream_binding() if reply.source.stream_session_id else None
            if reply.source.stream_session_id and stream_binding is None:
                raise PermissionError("Stream association expired")
            if route.stream_voice_required and (not route.includes("discord_voice") or speech is None):
                raise RuntimeError("Stream Discord voice unavailable")
            if route.includes("local_http_text") and local_api is not None and runtime.current_valid():
                local_api.deliver(reply)
            if route.includes("mobile_text") and mobile_gateway is not None and runtime.current_valid():
                mobile_gateway.deliver(reply)
            if route.console_echo and runtime.current_valid():
                print("Jade:", reply.text)
            if route.avatar_intent and avatar_client is not None and runtime.current_valid():
                try:
                    avatar_client.set_intent(reply.intent)
                except Exception:
                    LOG.warning("Jade optional output failed: avatar intent")

            async def optional(label, action, *, timeout=20):
                if not runtime.current_valid():
                    return
                try:
                    await asyncio.wait_for(action(), timeout=timeout)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    LOG.warning("Jade optional output failed: %s", label)

            if route.twitch_oral_required:
                if not route.includes("local_audio") or speech is None or not runtime.current_valid():
                    raise RuntimeError("Twitch oral delivery unavailable")
                played = await speech.speak(reply)
                if played is not True:
                    raise RuntimeError("Twitch oral delivery not confirmed")
            elif route.includes("twitch_text") and twitch_client is not None:
                await optional("twitch", lambda: twitch_client.send_chat(reply.text))
            if route.includes("discord_text") and discord_client is not None:
                if not runtime.current_valid():
                    raise PermissionError("Discord text reply expired")
                # Delivery is REQUIRED for a Discord reply, not an optional
                # decoration: an undelivered DM must not be stored as "sent"
                # or trigger autonomous curation. Never log private contents.
                extra = ({"attachments": reply.attachments} if reply.attachments else {})
                sent = await asyncio.wait_for(discord_client.send_chat(
                    reply.source.channel, reply.text,
                    source_message_id=reply.source.message_id, **extra), timeout=20)
                if not sent:
                    raise RuntimeError("Discord message delivery not confirmed")
                observe_delivery("transport_accepted", "discord_text", proof="discord_api")
            if route.voice_document and discord_client is not None:
                authorize = getattr(discord_voice_bridge, "reply_authorized", None)
                if not runtime.current_valid() or not callable(authorize) or not authorize(reply.source):
                    raise PermissionError("Discord voice document session expired")
                sent = await discord_client.send_chat(
                    reply.source.channel,
                    "Voici les documents demandés (disponibles pendant 24 h).",
                    attachments=reply.attachments)
                if not sent:
                    raise RuntimeError("Discord voice document not delivered")
            if (route.vts_speaking and vts_client is not None
                    and config.vts_speak_hotkey and not reply.spoken):
                # Optional animation runs independently; voice starts immediately
                # and the turn is not blocked by a 20-second VTube Studio timeout.
                vts_task = asyncio.create_task(
                    optional("vts", lambda: vts_client.trigger_hotkey(config.vts_speak_hotkey)))
                vts_tasks.add(vts_task)
                vts_task.add_done_callback(vts_tasks.discard)
            if route.stream_voice_required:
                observer = None
                if avatar_client is not None and runtime.current_valid():
                    try:
                        render = avatar_client.observer("discord")
                        def observer(event, value):
                            if event in ("end", "pcm_end") or runtime.current_valid():
                                render(event, value)
                    except Exception:
                        LOG.warning("Jade optional output failed: stream observer")
                await speech.speak_stream(reply, stream_binding,
                    valid=runtime.current_valid, observer=observer)
                return
            if (speech is not None and not reply.spoken and not route.twitch_oral_required
                    and (route.includes("local_audio") or route.includes("discord_voice"))):
                # SpeechOutput owns a single deadline from queue to playback.
                if route.includes("discord_voice"):
                    # Console diagnostics are not delivery to the voice
                    # interlocutor. An unconfirmed PCM/WAV must not trigger
                    # successful-exchange memory or autonomous curation.
                    played = await speech.speak(reply)
                    if played is not True:
                        raise RuntimeError("Discord voice playback not confirmed")
                else:
                    await optional("voice", lambda: speech.speak(reply), timeout=None)

        async def on_incident(incoming, incident):
            # No LLM/TTS call or cross-post. DiscordTextPolicy marked the
            # source as a direct request on the authorized original channel.
            if incoming.platform == "discord" and discord_client is not None:
                await discord_client.send_chat(
                    incoming.channel, incident.message,
                    source_message_id=incoming.message_id)
            elif incoming.platform in ("console", "microphone"):
                print("Jade (indisponible) :", incident.message)

        def start_early_voice(source):
            if not OutputRouter.can_start_early(source, has_speech=speech is not None,
                                                discord_voice=discord_voice_bridge is not None):
                return None
            turn = speech.start_early(source)
            if (turn is not None and source.platform != "discord_voice"
                    and vts_client is not None and config.vts_speak_hotkey):
                async def trigger_vts():
                    try:
                        await asyncio.wait_for(vts_client.trigger_hotkey(config.vts_speak_hotkey), timeout=20)
                    except asyncio.CancelledError:
                        raise
                    except Exception:
                        LOG.warning("Jade optional output failed: vts")

                # The turn invokes this once, concurrently with its first audio.
                turn.on_first_sentence = trigger_vts
            return turn

        def describe_delivery(reply):
            return OutputRouter.plan(
                reply, has_speech=speech is not None,
                audio_output=config.audio_output,
                discord_voice=discord_voice_bridge is not None,
                twitch_text=twitch_client is not None and not twitch_voice and config.twitch_send,
                twitch_voice=twitch_client is not None and twitch_voice,
                discord_text=discord_client is not None,
                local_http=local_api is not None,
                mobile=mobile_gateway is not None, avatar=avatar_client is not None,
                vts=vts_client is not None and bool(config.vts_speak_hotkey),
                stream_binding=runtime.current_stream_binding())

        from src.jade_runtime.web_search import build_web_search_service
        web_service = None
        search = None
        try:
            if providers is not None and config.web_enabled:
                search = provider_scope.registered("web", providers.web, config, exclusive=True)
                web_service = build_web_search_service(config, provider=search)
            else:
                web_service = build_web_search_service(config) if live else None
        except (OSError, RuntimeError):
            # A failed optional search module must not disable dialogue or
            # trigger construction of an alternative paid provider.
            if search is not None:
                try:
                    await provider_scope.release(search)
                except (OSError, RuntimeError):
                    LOG.warning("Optional search adapter cleanup failed")
            LOG.warning("Optional web search unavailable; conversation preserved")
        if web_service is not None:
            if web_service.reader is not None:
                web_service.reader.watches.start()
            scopes.push_async_callback(web_service.close)
        if live and (mobile or discord):
            from src.jade_runtime.reminders import ReminderService
            reminders = ReminderService(
                Path(config.memory_db_path).with_name("jade-reminders.sqlite3"),
                memory_store=memory.store if memory is not None else None,
                vapid_public=config.push_vapid_public,
                vapid_private=config.push_vapid_private,
                vapid_subject=config.push_vapid_subject)
        runtime = Runtime(dialogue, on_reply, config.max_queue,
                          on_stream_start=(start_early_voice if speech and config.early_voice else None),
                          delivery_plan=describe_delivery,
                          memory_service=memory, on_incident=on_incident,
                          cross_channel=cross_channel, web_service=web_service,
                          document_service=documents, reminder_service=reminders,
                          max_generating=config.max_parallel_generations,
                          max_active_turns=config.max_active_turns, drop_classic_busy=True)
        from src.jade_runtime.perception import PRIVATE_VISION_ENABLED
        vision = None
        if PRIVATE_VISION_ENABLED and mobile and providers is not None and providers.vision is not None:
            if components.mobile is not None:
                raise ValueError("vision requires the native private mobile gateway")
            from src.jade_runtime.perception import PrivatePerception
            # An optional provider startup failure must not stop unrelated
            # conversation. A malformed contract (ValueError) is still fatal.
            try:
                candidate = provider_scope.construct("vision", providers.vision, ("describe_png",),
                                                     config, exclusive=True)
            except (OSError, RuntimeError):
                LOG.warning("Optional local vision unavailable; conversation preserved")
            else:
                vision = PrivatePerception(candidate)
        elif mobile and components.mobile is None and providers is None:
            from src.jade_runtime.local_image import WindowsImageReader
            from src.jade_runtime.perception import PrivatePerception
            image_reader = WindowsImageReader.available()
            if image_reader is not None:
                vision = PrivatePerception(image_reader)
        world_weather = None
        if live or mobile:
            from src.jade_runtime.world_weather import WorldWeather
            world_weather = WorldWeather()
        if live:
            from src.jade_runtime.runtime_actions import RuntimeActions, Capability, HotSetting
            from src.jade_runtime.channel_status import observe_channels
            from src.jade_runtime.source_index import SourceIndex
            from src.jade_runtime.trading_status import TradingStatusReader, TradingStatusUnavailable
            trading_reader = None
            if trading_url:
                try:
                    trading_reader = TradingStatusReader(trading_url)
                except TradingStatusUnavailable:
                    LOG.warning("Lecture Hyperliquid désactivée : URL du tableau de bord invalide")
            actions = RuntimeActions(memory.store if memory is not None else None,
                                     source=SourceIndex(Path(__file__).parent,
                                                        project_folders=getattr(config, "project_folders", "")),
                                     health=lambda: {**runtime.supervision_status(),
                                                     "contracts": provider_scope.contract_report()},
                                      identity=dialogue.identity, documents=documents,
                                      trading_reader=trading_reader, mood=dialogue.mood)
            actions.channel_status = lambda: observe_channels(
                discord=discord_client, voice=discord_voice_bridge, mobile=mobile_gateway,
                live=live_manager, twitch=twitch_client, avatar=avatar_client)
            actions.register_world_weather_reader(world_weather.consult)
            if providers is None:
                from src.jade_runtime.config import mobile_private_dir
                from src.jade_runtime.mobile_local_outfit import LocalOutfit
                from src.jade_runtime.wardrobe_views import WardrobeViews
                if profile := mobile_private_dir():
                    actions.wardrobe_views = WardrobeViews(profile, LocalOutfit(profile))
            runtime.runtime_actions = actions
            # Probes describe actual composition, not remote connection health.
            for name, description, probe in (
                ("dialogue", "Conversation classique", lambda: chat is not None),
                ("memory", "Mémoire locale", lambda: memory is not None),
                ("cognition.identity", "Identité cognitive persistante", lambda: actions.identity is not None),
                ("cognition.supervised", "Préférences supervisées libres et contrôles vocaux typés, lecture/écriture naturelle, pas réentraînement", lambda: actions.identity is not None),
                ("cognition.traits", "Évolution autonome de traits fondés sur souvenirs", lambda: actions.identity is not None),
                ("self.source", "Code et projets Git, recherche et comparaison locales", lambda: actions.source is not None),
                ("self.diagnostic", "Autodiagnostic local agrégé", lambda: actions.health is not None),
                ("continuity", "Continuité des tâches et transferts autorisés", lambda: cross_channel is not None),
                ("web", "Recherche à la demande", lambda: web_service is not None and web_service.provider is not None),
                ("web_reader", "Lecture des pages web", lambda: web_service is not None and web_service.reader is not None),
                ("world.weather", "Météo actuelle et ambiance rendue dans le salon mobile",
                 lambda: world_weather is not None),
                ("documents", "Documents", lambda: documents is not None),
                ("reminders", "Rappels", lambda: reminders is not None),
                ("speech", "Synthèse vocale classique", lambda: voice_services is not None and (voice or mobile)),
                ("mobile", "Passerelle mobile", lambda: mobile_gateway is not None),
                ("mobile.live", "Live mobile", lambda: live_manager is not None),
                ("vision.private", "Chat mobile, lecture locale d’une image choisie (couleurs et texte estimés). "
                 "Seul un extrait envoyé dans un message devient conversationnel.",
                 lambda: vision is not None and mobile_gateway is not None),
                ("discord.text", "Transport Discord écrit", lambda: discord_client is not None),
                ("discord.voice", "Transport Discord vocal", lambda: discord_voice_bridge is not None),
                ("discord.live", "Adaptateur Live Discord (politique mensuelle séparée)",
                    lambda: discord_voice_bridge is not None and discord_voice_bridge.live is not None),
                ("twitch", "Transport Twitch", lambda: twitch_client is not None),
                ("http", "Passerelle HTTP locale", lambda: local_api is not None),
                ("avatar.windows", "Renderer Windows existant", lambda: avatar_client is not None),
                ("avatar.mobile", "Contrat r21 mobile ; état du client à consulter séparément", lambda: mobile_gateway is not None),
            ):
                actions.register_capability(Capability(name, description,
                    lambda probe=probe: "raccordé" if probe() else "indisponible"))
            actions.register_setting(HotSetting("dialogue.reply_probability", 0, 1,
                lambda: dialogue.random_reply_rate, lambda value: setattr(dialogue, "random_reply_rate", value)))
        await runtime.start()
        async def stop_runtime():
            remaining = 5 if shutdown_deadline is None else max(
                0.001, shutdown_deadline - asyncio.get_running_loop().time())
            await runtime.stop(graceful=False, timeout=remaining)
        scopes.push_async_callback(stop_runtime)
        from src.jade_runtime.mission_config import MISSIONS_ENABLED
        if live:
            actions.register_capability(Capability("missions.local", "Missions/routines locales (suspendues jusqu’à IA locale)",
                lambda: "raccordé" if runtime.missions is not None and runtime.missions.running else "indisponible"))
        if (MISSIONS_ENABLED and live and memory is not None and providers is not None
                and providers.mission_local is not None):
            from src.jade_runtime.mission_engine import MissionEngine, diagnostic_plan, local_inventory_plan
            try:
                from src.jade_runtime.mission_planning import local_backend_revision
                mission_backend = provider_scope.make("mission_local", providers.mission_local, config,
                                                      ("propose_plan", "reason"))
                local_backend_revision(mission_backend)
                engine = MissionEngine(memory.store, (diagnostic_plan(runtime, actions),
                    local_inventory_plan(memory.store, actions.source)), local_backend=mission_backend,
                    can_start=lambda: runtime.state == "RUNNING" and runtime.queue.empty()
                        and runtime.concurrency_status()["generating"] < runtime.max_generating)
                await engine.start()
                runtime.missions = engine
                scopes.push_async_callback(engine.close)
                actions.register_automation_reader(engine.observations)
            except (OSError, sqlite3.Error, ValueError, RuntimeError):
                LOG.warning("Local mission engine unavailable; conversation preserved")
        elif live and memory is not None and providers is None:
            from src.jade_runtime.local_reports import LocalReports
            actions.reports = LocalReports(runtime, actions)
            scopes.push_async_callback(actions.reports.close)
            actions.register_capability(Capability(
                "reports.local", "Bilans sur demande du propriétaire, diagnostic et inventaire Git et mémoire",
                lambda: "raccordé" if actions.reports is not None else "indisponible"))
        scopes.push_async_callback(stop_vts_tasks)
        if http:
            from src.jade_runtime.local_http import LocalHTTP
            if components.local_http is None:
                local_api = LocalHTTP(runtime, token=config.http_token, port=config.http_port)
            else:
                local_api = provider_scope.registered("local_http", components.local_http, runtime, token=config.http_token, port=config.http_port)
        if mobile:
            from src.jade_runtime.mobile_gateway import MobileGateway
            from src.jade_runtime.live_runtime import create_mobile_live
            from src.jade_runtime.config import mobile_private_dir
            if providers is None:
                live_manager = await create_mobile_live(runtime, config)
            elif providers.mobile_live is not None:
                mobile_provider = provider_scope.registered("mobile_live", providers.mobile_live, config)
                live_manager = await create_mobile_live(runtime, config, provider=mobile_provider,
                                                        provider_authorized=True)
            else:
                LOG.info("Explicit provider selection: mobile Live unavailable; classic only")
            if live_manager is not None:
                if live_manager.bridge is not None:
                    scopes.push_async_callback(live_manager.bridge.close)
                scopes.push_async_callback(live_manager.stop)
            def build_mobile(factory, **options):
                return factory(runtime, voice_services, token=config.mobile_token, port=config.mobile_port,
                billing_admin_key=config.billing_admin_key if providers is None else "",
                owner_login=config.mobile_owner_login,
                public_origin=config.mobile_public_origin,
                vendor_dir=Path(config.mobile_vendor_dir) if config.mobile_vendor_dir else None,
                model_dir=Path(config.mobile_model_dir) if config.mobile_model_dir else None,
                second_model_dir=Path(config.mobile_second_model_dir) if config.mobile_second_model_dir else None,
                avatar_intent_enabled=config.avatar_intent_enabled,
                reminder_service=reminders, live_manager=live_manager,
                **({"vision": vision} if vision is not None else {}), **options)
            if components.mobile is None:
                mobile_gateway = build_mobile(MobileGateway, world_weather=world_weather,
                    notebook_origin=getattr(config, "notebook_origin", ""),
                    device_dir=mobile_private_dir() if providers is None else None,
                    **({"adapter_mode": True} if providers is not None else {}))
            else:
                mobile_gateway = provider_scope.registered("mobile", lambda: build_mobile(components.mobile))
        social_policy = None
        if discord and live and config.memory_enabled and config.social_hybrid_enabled:
            from src.jade_runtime.cost_guard import CostGuard
            from src.jade_runtime.social_intelligence import HybridSocialPolicy
            guard = CostGuard(Path(config.memory_db_path))
            social_policy = HybridSocialPolicy(
                chat, guard, daily_usd=config.social_budget_daily_usd,
                monthly_usd=config.social_budget_monthly_usd)
        if discord_voice:
            from src.jade_runtime.discord_voice import OpenVoiceBridge
            activity_options = {}
            if providers is not None and providers.pcm_activity is not None:
                activity_options["activity_detector"] = provider_scope.registered("pcm_activity", providers.pcm_activity, config)
            discord_voice_bridge = OpenVoiceBridge(
                voice_services, runtime, config.discord_voice_channel,
                group_reply_rate=config.discord_voice_auto_rate, **activity_options)
            if runtime.runtime_actions is not None:
                runtime.runtime_actions.register_adapter_settings(discord_voice_bridge)
            speech.secondary_player = discord_voice_bridge
            # Discord avatar playback is disabled until an authorized Stream session exists.
            from src.jade_runtime.global_spend import GlobalSpendCollector
            from src.jade_runtime.discord_live_policy import DiscordLiveSpendPolicy
            from src.jade_runtime.discord_live import create_discord_live

            async def publish_discord_live_reply(reply):
                if discord_client is None or not reply.attachments:
                    return False
                return await discord_client.send_chat(
                    reply.source.channel,
                    "Voici les documents demandés (disponibles pendant 24 h).",
                    attachments=reply.attachments)

            if providers is not None and providers.discord_live is None:
                LOG.info("Explicit provider selection: Discord Live unavailable; classic only")
            else:
                try:
                    if providers is None:
                        spend_collector = GlobalSpendCollector(
                            admin_key=config.billing_admin_key,
                            tavily_key=config.tavily_api_key,
                            web_enabled=config.web_enabled and config.web_provider == "tavily",
                            db_path=Path(config.live.usage_db_path).with_name("jade-global-spend.sqlite3"))
                    else:
                        spend_collector = provider_scope.registered("spend", providers.spend, config)
                        providers.validate_spend_path(config, getattr(spend_collector, "db_path", None))
                    discord_live_policy = DiscordLiveSpendPolicy(spend_collector)
                    await discord_live_policy.start()
                    scopes.push_async_callback(discord_live_policy.close)
                except (OSError, sqlite3.Error, ValueError):
                    LOG.error("Discord monthly usage tracking unavailable; Discord uses classic voice")
                    discord_live_policy = None
            if discord_live_policy is not None:
                discord_options = {}
                if providers is not None:
                    discord_options = {"provider": provider_scope.registered("discord_live", providers.discord_live, config),
                        "provider_authorized": True}
                discord_voice_bridge.live = await create_discord_live(
                    discord_voice_bridge, runtime, config, discord_live_policy,
                    publish_reply=publish_discord_live_reply,
                    set_avatar_intent=None,
                    **discord_options)
                if discord_voice_bridge.live is not None:
                    scopes.push_async_callback(discord_voice_bridge.live.shutdown)
            if mobile_gateway is not None:
                mobile_gateway.discord_live_policy = discord_live_policy
                mobile_gateway.discord_live_adapter = discord_voice_bridge.live

        async def accept(message):
            # Twitch needs the Work.finished signal to ignore stale chat while replying.
            return await runtime.submit(message)

        try:
            if twitch:
                from src.jade_runtime.twitch_irc import TwitchIRC
                if components.twitch is not None:
                    twitch_client = provider_scope.registered("twitch", components.twitch, login=config.twitch_login,
                        token=config.twitch_oauth, channel=config.channel, on_message=accept,
                        send_enabled=twitch_text_enabled)
                elif config.twitch_auto_refresh:
                    from src.jade_runtime.private_backup import sync_private_backup
                    from src.jade_runtime.twitch_rotation import TwitchTokenManager
                    from src.utility.private_config import secrets_file
                    twitch_manager = TwitchTokenManager(
                        secrets_file(), sync_backup=sync_private_backup,
                        login=config.twitch_login, send_enabled=twitch_text_enabled)
                    identity = await asyncio.to_thread(twitch_manager.check)
                    if identity.backup_pending:
                        LOG.error("Sauvegarde privée Twitch non synchronisée ; intervention nécessaire")
                    token = identity.access_token
                    twitch_manager.login = identity.login
                else:
                    identity = await asyncio.to_thread(
                        validate_twitch_token, config.twitch_oauth,
                        login=config.twitch_login, send_enabled=twitch_text_enabled)
                    token = config.twitch_oauth
                if components.twitch is None:
                    twitch_client = TwitchIRC(
                        login=identity.login, token=token,
                        channel=config.channel, on_message=accept,
                        send_enabled=twitch_text_enabled)
            if discord:
                from src.jade_runtime.discord_text import DiscordText
                def build_discord(factory):
                    return factory(config.discord_token, accept, send_enabled=True,
                    voice_bridge=discord_voice_bridge, bot_name=config.bot_name,
                    auto_rate=config.discord_text_auto_rate,
                    cooldown_seconds=config.discord_text_cooldown_seconds,
                    social_policy=social_policy,
                    document_store=documents.store if documents else None)
                if components.discord is None:
                    discord_client = build_discord(DiscordText)
                else:
                    discord_client = provider_scope.registered("discord", lambda: build_discord(components.discord))
                set_busy = getattr(type(discord_client), "set_classic_busy_check", None)
                if callable(set_busy):
                    set_busy(discord_client, runtime.classic_busy)
                if runtime.runtime_actions is not None:
                    runtime.runtime_actions.register_adapter_settings(discord_client)
                set_stream_input = getattr(type(discord_client), "set_stream_input_check", None)
                if callable(set_stream_input):
                    set_stream_input(discord_client, runtime.stream_input_allowed)

            if (mobile_gateway is not None and twitch_client is not None and discord_voice_bridge is not None
                    and speech is not None and memory is not None
                    and callable(getattr(memory.store, "is_goldaj", None))):
                from src.jade_runtime.stream_control import StreamControl
                stream_control = StreamControl(runtime, discord_voice_bridge,
                    twitch_client=lambda: twitch_client, twitch_channel=config.channel.casefold(),
                    is_owner=lambda speaker: memory.store.is_goldaj(("discord", str(speaker))))
                mobile_gateway.stream_control = stream_control

            if twitch or discord or mic or http or mobile:
                print("Jade connecteurs activés. Quitter avec Ctrl+C.")
                tasks = []
                try:
                    if twitch_client is not None:
                        if twitch_manager is not None:
                            from src.jade_runtime.twitch_managed import run_managed_twitch
                            tasks.append(asyncio.create_task(run_managed_twitch(twitch_client, twitch_manager)))
                        else:
                            tasks.append(asyncio.create_task(twitch_client.connect_forever()))
                    if discord_client is not None:
                        tasks.append(asyncio.create_task(discord_client.connect_forever()))
                    if mic:
                        print("Microphone activé : audio transmis au fournisseur STT sélectionné." if providers is not None
                              else "Microphone activé : audio transmis à OpenAI STT.")
                        if components.microphone is None:
                            microphone = VoiceInput(voice_services, runtime, audio_gate=audio_gate)
                        else:
                            microphone = provider_scope.registered("microphone", components.microphone, voice_services, runtime, audio_gate=audio_gate)
                        tasks.append(asyncio.create_task(microphone.loop()))
                    if local_api is not None:
                        tasks.append(asyncio.create_task(local_api.serve_forever()))
                    if mobile_gateway is not None:
                        tasks.append(asyncio.create_task(mobile_gateway.serve_forever()))
                    if reminders is not None:
                        async def send_reminder_to_discord(channel, text):
                            if discord_client is None:
                                return False
                            return await discord_client.send_chat(channel, text)
                        tasks.append(asyncio.create_task(
                            reminders.run_forever(discord_sender=send_reminder_to_discord)))
                    stop_signal = os.environ.get("JADE_RUNNER_STOP_FILE", "")
                    if stop_signal:
                        tasks.append(asyncio.create_task(_watch_runner_stop(stop_signal)))
                    done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_EXCEPTION)
                    for task in done:
                        if not task.cancelled() and not isinstance(task.exception(), _RunnerStopRequested):
                            task.result()
                finally:
                    shutdown_deadline = asyncio.get_running_loop().time() + 5
                    runtime.begin_shutdown()
                    for task in tasks:
                        task.cancel()
                    if audio_gate is not None:
                        try:
                            await asyncio.wait_for(audio_gate.close(), timeout=min(
                                2, max(0.001, shutdown_deadline - asyncio.get_running_loop().time())))
                        except TimeoutError:
                            LOG.error("Audio capture did not stop within the shutdown deadline")
                    if tasks:
                        finished, pending = await asyncio.wait(tasks, timeout=max(
                            0, shutdown_deadline - asyncio.get_running_loop().time()))
                        for task in finished:
                            if not task.cancelled() and task.exception() is not None:
                                LOG.warning("Connector stopped with an error during shutdown")
                        if pending:
                            LOG.error("Some connector tasks did not stop within the deadline")
            else:
                print("Jade :", ("adaptateurs explicites" if providers is not None else "API OpenAI") if live else "démo hors ligne",
                      "(quitter avec /exit)")
                while True:
                    line = await asyncio.to_thread(input, "Vous: ")
                    if line.strip() in ("/exit", "/quit"):
                        break
                    if line.strip():
                        await runtime.submit(Incoming(
                            platform="console", author="local", text=line,
                            force_reply=True))
                        await runtime.idle()
        except (EOFError, KeyboardInterrupt):
            pass
        finally:
            if live_manager is not None:
                await live_manager.stop()
            await stop_runtime()


def main():
    start_session_logging()
    parser = argparse.ArgumentParser(description="Jade modular runtime")
    parser.add_argument("--live", action="store_true", help="Enable billed OpenAI requests")
    parser.add_argument("--voice", action="store_true", help="Billed OpenAI TTS via local ffplay")
    parser.add_argument("--mic", action="store_true", help="Capture microphone for OpenAI STT")
    parser.add_argument("--twitch", action="store_true", help="Read Twitch IRC chat")
    parser.add_argument("--discord", action="store_true", help="Read Discord guild text")
    parser.add_argument("--vts", action="store_true", help="Control localhost VTube Studio")
    parser.add_argument("--http", action="store_true",
                        help="Authenticated loopback-only text API")
    parser.add_argument("--discord-voice", action="store_true",
                        help="Explicitly receive Discord voice and send audio to OpenAI STT")
    parser.add_argument("--avatar", action="store_true",
                        help="Display the animated Live2D r21 avatar")
    parser.add_argument("--mobile", action="store_true",
                        help="Start the owner-only mobile PWA on localhost")
    parser.add_argument("--all-channels", action="store_true",
                        help="Start all inputs and avatar simultaneously; no channel mode selection")
    parser.add_argument("--preflight", action="store_true",
                        help="Check settings and local dependencies with zero provider/network calls")
    args = vars(parser.parse_args())
    all_channels = args.pop("all_channels")
    preflight = args.pop("preflight")
    if all_channels:
        # A single instance for all transports; no channel takes precedence.
        # VTS is an optional alternate renderer, used only when configured;
        # the autonomous r21 avatar is started in every case.
        settings = Settings.load()
        args.update(live=True, voice=True, mic=True, twitch=True,
                    discord=settings.discord_enabled,
                    discord_voice=settings.discord_enabled, http=True,
                    avatar=True, mobile=True, vts=settings.vts_enabled,
                    all_channels=True)
    elif args["discord"] or args["discord_voice"]:
        settings = Settings.load()
        args["discord"], args["discord_voice"] = selected_discord_channels(
            settings.discord_enabled, args["discord"], args["discord_voice"])
    if preflight:
        from src.jade_runtime.diagnostics import inspect_environment
        try:
            config = Settings.load()
            checks = inspect_environment(config, **args)
        except ValueError as exc:
            print("Configuration invalide:", exc)
            raise SystemExit(2) from exc
        for check in checks:
            status = "OK" if check.ok else ("ERREUR" if check.required else "INFO")
            print(f"[{status}] {check.name}: {check.detail}")
        if any(check.required and not check.ok for check in checks):
            raise SystemExit(2)
        print("Préflight terminé. Aucun appel OpenAI, aucune connexion, aucun microphone.")
        return
    try:
        asyncio.run(console(**args))
    except KeyboardInterrupt:
        pass
    except Exception:
        LOG.exception("Jade startup/runtime failed")
        raise


if __name__ == "__main__":
    main()
