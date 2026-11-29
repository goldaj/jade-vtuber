"""Versioned semantic vocal identity, independent of provider credentials.

The target is not an acoustic equivalence guarantee. Native mappings preserve
the exact owner-selected settings and instructions; an alternate provider must
declare what it actually supports rather than silently fall back.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .intent_engine import normalize_intent, voice_direction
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


class VoiceProfileAdapter(Protocol):
    """Future local adapters resolve semantics to their own explicit settings."""
    def resolve(self, identity: VoiceIdentity, intent: str): ...


def classic_voice(settings, *, identity=JADE_VOICE_IDENTITY):
    # The current classic path has a separate local DSP. Legacy Speech API
    # accepts speed but not the Realtime intention directions.
    model = settings.tts_model
    realtime = model.startswith(("gpt-realtime", "gpt-4o-realtime"))
    return ClassicVoiceMapping(
        identity, settings.voice, settings.tts_speed, classic_pitch(settings),
        VoiceCapabilities(semantic_intent=realtime, pace=True, pitch=True,
                          custom_voice=False, pronunciation=False))


def classic_pitch(settings):
    # Preserve optional caller/double behavior and the existing DSP settings.
    return getattr(settings, "tts_pitch_semitones", 0.0)


def live_voice(name, custom_id, style, *, identity=JADE_VOICE_IDENTITY):
    selection = LiveVoice(name, custom_id)
    selection.validate()
    if style not in ("", *LIVE_VOICE_STYLE_PROMPTS) or (style and not custom_id):
        raise ValueError("unsupported Live voice style")
    # Pace and emotional delivery are prompt guidance, not deterministic knobs.
    return LiveVoiceMapping(identity, selection, style, VoiceCapabilities(
        semantic_intent=True, pace=False, pitch=False, custom_voice=True,
        pronunciation=False))


def live_intent_direction(style, label):
    intent = normalize_intent(label)
    if style == "friponne":
        return FRIPONNE_PACE_PROMPT + (
            f" Joue l’intention « {intent} » en gardant ce débit." if intent != "neutral" else "")
    return voice_direction(intent)
