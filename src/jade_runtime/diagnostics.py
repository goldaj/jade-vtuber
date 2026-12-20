"""Offline preflight: no provider calls, sockets, microphone capture or bills."""
from dataclasses import dataclass
from importlib.util import find_spec
from importlib import metadata
import os
from shutil import which
from .discord_config import selected_discord_channels


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str
    required: bool = True


def _installed(module):
    try:
        return find_spec(module) is not None
    except (ImportError, ModuleNotFoundError, ValueError):
        return False


def _discord_stack_ok():
    try:
        metadata.distribution("discord.py")
    except metadata.PackageNotFoundError:
        return False
    for package in ("discord", "py-cord", "nextcord", "disnake"):
        try:
            metadata.distribution(package)
        except metadata.PackageNotFoundError:
            continue
        return False
    return _installed("discord")


def inspect_environment(settings, *, live=False, voice=False, mic=False,
                        twitch=False, discord=False, vts=False,
                        discord_voice=False, http=False, avatar=False,
                        mobile=False, all_channels=False):
    """Return explicit diagnostics without connecting to any external service.

    Checks of installed packages, configured flags and presence of secrets are
    not a validation that paid APIs, audio or OAuth work in the real world.
    """
    checks = [Check("Configuration Jade", True, "Format vérifié localement")]
    requested_discord = discord or discord_voice
    discord, discord_voice = selected_discord_channels(
        settings.discord_enabled, discord, discord_voice)
    if requested_discord and not settings.discord_enabled:
        checks.append(Check("Discord désactivé", True,
                            "DISCORD_ENABLED=False : aucun transport Discord", required=False))
    selected = any((voice, mic, twitch, discord, vts, discord_voice, http, mobile))
    if selected and not live:
        checks.append(Check("Mode live", False,
                            "Les connecteurs nécessitent --live"))
    if avatar:
        from .avatar import MODEL, SCRIPT
        from .avatar_r21 import native_manifest
        try:
            native_manifest(MODEL)
            ready = SCRIPT.is_file()
        except (OSError, ValueError, TypeError, RuntimeError):
            ready = False
        checks.append(Check("Avatar r21", ready,
                            "Manifeste, textures, repos et dix paires A/B" if ready else
                            "Lanceur ou paquet r21 incomplet. Vérifier git lfs pull."))
        checks.append(Check("Moteur Live2D", all(_installed(name) for name in ("live2d", "pygame", "OpenGL")),
                            "Extra avatar requis. Affichage OpenGL non testé."))
    if live:
        checks.append(Check(
            "OpenAI API", bool(settings.api_key.strip())
            and settings.api_key.strip() != "example",
            "Présence d'une clé uniquement, sans appel ni affichage"))
        checks.append(Check("SDK OpenAI", _installed("openai"),
                            "Dépendance Python installée, API non testée"))
        from .assets import load_prompt
        try:
            load_prompt()
            prompt_ok = True
        except ValueError:
            prompt_ok = False
        checks.append(Check("Persona", prompt_ok, "Fichier lisible et non vide, contenu masqué"))
    if live and settings.web_reader_enabled:
        checks.append(Check("Lecteur Web", all(_installed(mod) for mod in ("bs4", "lxml", "pypdf")),
                            "Lecture et PDF sur le PC, sans appel réseau", False))
        checks.append(Check("Playwright", _installed("playwright"),
                            "Module du navigateur local, démarrage de Chromium non testé", False))
    if live and settings.web_enabled:
        if settings.web_provider == "tavily":
            checks.append(Check("Tavily API", bool(settings.tavily_api_key.strip()),
                                "Clé présente (non affichée), accès réseau non testé"))
        else:
            local = settings.searxng_url != "wsl" or (
                which("wsl.exe") and os.path.isfile("D:/Codex/tools/jade-searxng/settings.yml"))
            checks.append(Check("SearXNG", bool(local), "Configuration locale, recherche non testée", False))
        checks.append(Check("Journal web", os.path.isabs(settings.web_log_dir),
                            "Dossier privé des journaux JSONL par session ; écriture non testée"))
    if voice:
        parent = settings.subtitle_path.parent
        checks.append(Check("Sous-titres", parent.is_dir() and os.access(parent, os.W_OK),
                            "Dossier existant accessible en écriture, sans création de fichier"))
        if settings.audio_output == "ffplay":
            checks.append(Check(
                "Lecture locale WAV", which("ffplay") is not None,
                "ffplay sur PATH, périphérique audio non testé"))
        else:
            checks.append(Check("Lecture WAV", bool(discord_voice),
                                "Choisir JADE_AUDIO_OUTPUT=ffplay ou Discord vocal"))
    if mic:
        checks.append(Check("Capture microphone", _installed("sounddevice"),
                            "sounddevice installé, aucun enregistrement réalisé"))
        if voice:
            checks.append(Check("Retour vocal du micro local",
                                settings.audio_output == "ffplay" and which("ffplay") is not None,
                                "Pour la voix locale : JADE_AUDIO_OUTPUT=ffplay et ffplay sur PATH"))
    if twitch:
        if settings.twitch_voice_reply:
            checks.append(Check("Twitch réponses orales", settings.audio_output == "ffplay" and which("ffplay") is not None,
                                "Twitch écrit vers audio local ffplay, sans réponse IRC"))
        elif all_channels:
            checks.append(Check(
                "Twitch réponses activées", settings.twitch_send,
                "Activer JADE_TWITCH_SEND=1 pour le repli texte explicitement sélectionné"))
        checks.append(Check(
            "Twitch activé", settings.twitch_enabled
            and all((settings.twitch_oauth, settings.channel)),
            "Jeton et canal présents ; login déduit si absent, OAuth et IRC non testés"))
    if discord:
        checks.append(Check(
            "Discord configuré", bool(settings.discord_token) and settings.discord_token != "example",
            "Jeton présent, permissions et serveur non testés"))
        checks.append(Check("SDK Discord", _discord_stack_ok(),
                            "discord.py installé sans pile Discord concurrente, connexion non tentée"))
    if discord_voice:
        checks.append(Check(
            "Discord vocal configuré",
            discord and voice and settings.discord_voice_channel > 0,
            "Canal initial configuré ; accès réel non testé"))
        checks.append(Check("Transport vocal Discord", _installed("discord.ext.voice_recv")
                            and _installed("nacl"),
                            "PCM/codec installés, périphériques non testés"))
        checks.append(Check("FFmpeg Discord", which("ffmpeg") is not None,
                            "ffmpeg sur PATH, lecture non testée"))
        checks.append(Check("Transport Live Discord", _installed("websockets"),
                            "WebSocket audio installé ; accès OpenAI et audio non testés",
                            required=False))
        checks.append(Check("Suivi mensuel Discord", bool(settings.billing_admin_key.strip())
                            and settings.billing_admin_key.strip() != "example",
                            "JADE_OPENAI_ADMIN_KEY permet de lire les coûts de toute l’organisation. "
                            "Sans suivi utilisable, Discord reste classique ; le mobile reste indépendant.",
                            required=False))
    if vts:
        from .vtube_studio import _validate_url
        try:
            _validate_url(settings.vts_url)
            local_url = True
        except (ValueError, TypeError):
            local_url = False
        checks.append(Check(
            "VTube Studio autorisé",
            settings.vts_enabled and bool(settings.vts_token) and local_url,
            "Jeton présent et URL locale uniquement, Cubism/WS non testés"))
        checks.append(Check("WebSocket VTS", _installed("websockets"),
                            "Client installé, VTube Studio non contacté"))
    if http:
        checks.append(Check(
            "API web privée", settings.http_enabled
            and len(settings.http_token) >= 32
            and 1024 <= settings.http_port <= 65535,
            "Jeton >=32 caractères, service lié à 127.0.0.1"))
        checks.append(Check(
            "Tailscale (option téléphone)", which("tailscale") is not None,
            "Optionnel, configuration Serve / ACL non testées", required=False))
    if mobile:
        from .mobile_gateway import R21_MODEL, VENDOR_NAMES, WEB_ROOT
        from .avatar_r21 import inventory, native_manifest, read_manifest
        from pathlib import Path
        vendor_dir = Path(settings.mobile_vendor_dir) if settings.mobile_vendor_dir else None
        checks.append(Check("Client mobile privé", settings.mobile_enabled
                            and len(settings.mobile_token) >= 32
                            and settings.mobile_port != settings.http_port
                            and bool(settings.mobile_owner_login.strip())
                            and settings.mobile_public_origin.startswith("https://"),
                            "Jeton privé et port distinct ; serveur lié à 127.0.0.1"))
        checks.append(Check("Interface PWA", (WEB_ROOT / "index.html").is_file(),
                            "Fichiers frontend présents, navigateur non testé"))
        try:
            if settings.mobile_second_model_dir:
                inventory(*read_manifest(Path(settings.mobile_second_model_dir), "Jade.model3.json"))
            else:
                native_manifest(R21_MODEL, web_root=WEB_ROOT)
            available = True
        except (OSError, ValueError, TypeError, RuntimeError):
            available = False
        checks.append(Check("Modèle mobile", available,
                            "Ressources locales vérifiées, rendu Android non testé" if available else
                            "Paquet absent ou incomplet. Vérifier le manifeste et Git LFS.",
                            required=False))
        checks.append(Check("SDK Web Live2D local", bool(vendor_dir) and all(
            (vendor_dir / name).is_file() for name in VENDOR_NAMES),
            "Bibliothèques à installer sur D: après contrôle de licence ; pas dans Git",
            required=False))
        checks.append(Check("Tailscale Serve", which("tailscale") is not None,
                            "HTTPS privé à configurer et tester manuellement",
                            required=all_channels))
        live_config = settings.live
        live_status = live_config.preflight(api_key_present=bool(
            settings.api_key.strip() and settings.api_key.strip() != "example"))
        checks.append(Check("Live mobile", live_status["available"],
                            "Prêt localement ; accès et voix non testés" if live_status["available"]
                            else ", ".join(live_status["reasons"]), required=live_config.enabled))
        checks.append(Check("Transport Live", _installed("httpx2") and _installed("websockets"),
                            "HTTP et sideband installés ; aucun appel ni capture",
                            required=live_config.enabled))
    return checks
