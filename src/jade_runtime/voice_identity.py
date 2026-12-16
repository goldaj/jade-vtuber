"""Versioned semantic vocal identity, independent of provider credentials.

The target is not an acoustic equivalence guarantee. Native mappings preserve
the exact owner-selected settings and instructions; an alternate provider must
declare what it actually supports rather than silently fall back.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .intent_engine import INTENTS, normalize_intent, voice_direction
from .cognitive_feedback import PACE_SPEEDS, pace_instruction
from .live_voice import (LiveVoice, LIVE_DELIVERY_PROMPT, FRIPONNE_PACE_PROMPT,
                         LIVE_VOICE_STYLE_PROMPTS)


@dataclass(frozen=True)
class VoiceIdentity:
    identifier: str = "jade"
    version: int = 1
    language: str = "fr-FR"
    timbre: str = "féminin, adulte, clair, haut, brillant"
    delivery: str = "rapide, articulée, naturelle, malicieuse et expressive"
    pronunciation: str = "français de France, fins de phrases intelligibles"
    continuity: str = "préserver le caractère et l'intention, sans imitation ni garantie acoustique"

    def public(self):
        return {"id": self.identifier, "version": self.version, "language": self.language,
                "timbre": self.timbre, "delivery": self.delivery,
                "pronunciation": self.pronunciation, "continuity": self.continuity}


JADE_VOICE_IDENTITY = VoiceIdentity()


@dataclass(frozen=True)
class VoiceCapabilities:
    """Declarative adapter support, not evidence from a listening test."""
    semantic_intent: bool
    pace: bool
    pitch: bool
    custom_voice: bool
    pronunciation: bool = False

    def __post_init__(self):
        if any(type(getattr(self, name)) is not bool for name in _VOICE_CONTROLS):
            raise ValueError("voice capabilities must be explicit booleans")

    def supported(self) -> frozenset[str]:
        return frozenset(name for name in _VOICE_CONTROLS if getattr(self, name))


_VOICE_CONTROLS = frozenset({"semantic_intent", "pace", "pitch", "custom_voice", "pronunciation"})


@dataclass(frozen=True)
class ClassicVoiceMapping:
    identity: VoiceIdentity
    voice: str
    speed: float
    pitch_semitones: float
    capabilities: VoiceCapabilities

    def intent_direction(self, label):
        return voice_direction(label) if self.capabilities.semantic_intent else ""


@dataclass(frozen=True)
class LiveVoiceMapping:
    identity: VoiceIdentity
    selection: LiveVoice
    style: str
    capabilities: VoiceCapabilities

    def api_voice(self):
        return self.selection.api_value()

    def instruction_sections(self):
        sections = []
        if self.style:
            sections.append("Direction vocale\n" + LIVE_VOICE_STYLE_PROMPTS[self.style])
        delivery = FRIPONNE_PACE_PROMPT if self.style == "friponne" else LIVE_DELIVERY_PROMPT
        sections.append("Jeu et débit\n" + delivery)
        return sections


class VoiceBinding(Protocol):
    """The normalized part of a provider-specific, locally resolved mapping."""
    @property
    def identity(self) -> VoiceIdentity: ...
    @property
    def capabilities(self) -> VoiceCapabilities: ...


class VoiceProfileAdapter(Protocol):
    """Resolve locally, without opening sessions or synthesizing speech."""
    @property
    def profile_version(self) -> int: ...
    @property
    def capabilities(self) -> VoiceCapabilities: ...
    def resolve(self, identity: VoiceIdentity, intent: str) -> VoiceBinding: ...


def resolve_voice(adapter: VoiceProfileAdapter, *, identity=JADE_VOICE_IDENTITY,
                  intent="neutral", required=frozenset()):
    """Negotiate before any synthesis. Never choose a second engine or voice.

    A supported control is an adapter declaration, not a listening result.
    The caller chooses which controls are indispensable for its task.
    """
    if (type(identity) is not VoiceIdentity or identity.identifier != "jade"
            or type(identity.version) is not int or identity.version != 1
            or type(getattr(adapter, "profile_version", None)) is not int
            or adapter.profile_version != identity.version):
        raise ValueError("unsupported voice profile version")
    if not isinstance(intent, str) or intent not in INTENTS:
        raise ValueError("unsupported voice intention")
    caps = getattr(adapter, "capabilities", None)
    if type(caps) is not VoiceCapabilities:
        raise ValueError("invalid voice capabilities")
    if type(required) is not frozenset or not required <= _VOICE_CONTROLS:
        raise ValueError("invalid required voice controls")
    if not required <= caps.supported():
        raise ValueError("required voice control unavailable")
    result = adapter.resolve(identity, intent)
    if (getattr(result, "identity", None) != identity
            or type(getattr(result, "capabilities", None)) is not VoiceCapabilities
            or result.capabilities != caps):
        raise ValueError("incompatible voice mapping")
    return result


class ClassicVoiceAdapter:
    profile_version = 1

    def __init__(self, settings, *, pace=None):
        self.settings = settings
        self.pace = pace
        realtime = settings.tts_model.startswith(("gpt-realtime", "gpt-4o-realtime"))
        # Pitch describes the existing separate local DSP, not a guarantee
        # that the host has the necessary filter installed.
        self.capabilities = VoiceCapabilities(semantic_intent=realtime, pace=True,
            pitch=True, custom_voice=False, pronunciation=False)

    def resolve(self, identity, intent):
        return ClassicVoiceMapping(identity, self.settings.voice,
            PACE_SPEEDS.get(self.pace, self.settings.tts_speed),
            classic_pitch(self.settings), self.capabilities)


class LiveVoiceAdapter:
    profile_version = 1
    # Pace and emotion are prompt guidance, not deterministic knobs.
    capabilities = VoiceCapabilities(semantic_intent=True, pace=False, pitch=False,
                                     custom_voice=True, pronunciation=False)

    def __init__(self, name, custom_id, style):
        self.selection = LiveVoice(name, custom_id)
        self.selection.validate()
        if style not in ("", *LIVE_VOICE_STYLE_PROMPTS) or (style and not custom_id):
            raise ValueError("unsupported Live voice style")
        self.style = style

    def resolve(self, identity, intent):
        return LiveVoiceMapping(identity, self.selection, self.style, self.capabilities)


def classic_voice(settings, *, identity=JADE_VOICE_IDENTITY, intent="neutral", pace=None):
    return resolve_voice(ClassicVoiceAdapter(settings, pace=pace), identity=identity, intent=intent)


def classic_pitch(settings):
    # Preserve optional caller/double behavior and the existing DSP settings.
    return getattr(settings, "tts_pitch_semitones", 0.0)


def live_voice(name, custom_id, style, *, identity=JADE_VOICE_IDENTITY):
    return resolve_voice(LiveVoiceAdapter(name, custom_id, style), identity=identity)


# These are choices of emphasis, independent of the selected speaking rate.
_INFLECTION = {
    "neutral": "",
    "playful": "Laisse deviner ton sourire et détache juste la chute.",
    "excited": "Donne de l’élan au début puis fais briller le mot décisif.",
    "curious": "Laisse la voix monter sur le détail qui t’intrigue.",
    "tender": "Arrondis les voyelles du passage affectueux puis relâche.",
    "reassuring": "Pose le premier mot et garde une fin stable, chaleureuse.",
    "serious": "Marque les faits clés avec netteté et termine sur une note posée.",
    "sad": "Adoucis l’attaque et fais descendre la fin, sans chuchoter.",
    "angry": "Accroche les consonnes sur le désaccord puis relâche, sans crier.",
    "surprised": "Fais un petit bond dans l’aigu sur le mot inattendu puis redescends.",
}


def live_intent_direction(style, label, *, pace=None):
    intent = normalize_intent(label)
    if pace in PACE_SPEEDS:
        return (pace_instruction(pace) + " " + _INFLECTION[intent]).rstrip()
    if style == "friponne":
        return (FRIPONNE_PACE_PROMPT + " " + _INFLECTION[intent]).rstrip()
    return voice_direction(intent)
