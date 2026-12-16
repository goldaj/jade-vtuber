"""Ephemeral tone per conversation, separate from a person's durable affinities."""

from collections import OrderedDict
from dataclasses import dataclass
import time

from .intent_engine import INTENT_DISPLAY_NAMES, normalize_intent


@dataclass(frozen=True)
class Tone:
    intent: str
    strength: float
    when: float
    reference: tuple[str, str, str] | None = None


class ConversationMood:
    # A surprise fades quickly. Let more settled moods survive short pauses.
    _half_life = {"surprised": 9, "excited": 45, "angry": 35, "curious": 60}

    def __init__(self, *, capacity=256, clock=time.monotonic):
        self._states = OrderedDict()
        self._capacity = capacity
        self.clock = clock

    def forget(self, key):
        self._states.pop(key, None)

    def current(self, key):
        value = self._states.get(key)
        if value is None:
            return None
        age = max(0, self.clock() - value.when)
        strength = value.strength * .5 ** (age / self._half_life.get(value.intent, 100))
        if age >= 480 or strength < .11:
            self.forget(key)
            return None
        return Tone(value.intent, strength, value.when)

    def for_reference(self, reference):
        """A last tone follows only the matching exchange and fades normally."""
        for key, stored in reversed(self._states.items()):
            if stored.reference == reference:
                return self.prompt(key)
        return ""

    def expressed(self, key, intent, *, source=None):
        current = self.current(key)
        label = normalize_intent(intent)
        self.forget(key)
        if label == "neutral":
            if not current or current.strength < .32:
                return
            label, strength = current.intent, current.strength * .35
        else:
            strength = .42
            if current and current.intent == label:
                strength = min(.86, strength + current.strength * .62)
        reference = None
        if source and source.message_id:
            from .memory_store import identity_of
            identity = identity_of(source)
            if identity:
                reference = (source.platform, identity[1], source.message_id)
        self._states[key] = Tone(label, strength, self.clock(), reference)
        if len(self._states) > self._capacity:
            self._states.popitem(last=False)

    def prompt(self, key):
        tone = self.current(key)
        if not tone:
            return ""
        degree = "marquée" if tone.strength > .6 else "légère" if tone.strength > .3 else "résiduelle"
        return (f"\nHumeur récente de Jade dans ce fil, nuance {degree} "
                f"({INTENT_DISPLAY_NAMES[tone.intent]}). Laisse-la s’estomper. "
                "Le nouvel échange prime. Tu peux changer de ton ou rester neutre. "
                "Cela ne décrit ni tes goûts ni l’interlocuteur.")


class LiveExpressionEvidence:
    """Pair one playback signal with one actual assistant turn in either arrival order.

    This is only evidence that speech started. It never certifies that a
    transcript was heard and must not drive retention or billing.
    """

    def __init__(self):
        self.user = None
        self.audible = False
        self.output = False
        self.intent = None
        self.counted = False

    def input(self, segment):
        if segment != self.user:
            self.user = segment
            self.audible = self.output = self.counted = False
            self.intent = None

    def playback(self, kind):
        if kind == "playing":
            self.audible = True
        elif kind == "interrupted":
            self.audible = False

    def take(self):
        if self.counted or not (self.audible and self.output and self.intent):
            return None
        self.counted = True
        return self.intent
