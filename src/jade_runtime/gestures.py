"""One semantic gesture decision per reply. No curves or face variant cross the wire."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

PILOTS = MappingProxyType(
    {
        "wave": "petit coucou de la main",
        "offer_palm": "présenter ou inviter, paume offerte",
        "hand_to_heart": "poser la main sur le cœur",
        "shrug": "hausser les épaules, deux paumes ouvertes",
        "step_back": "petit recul, mains levées",
        "victory": "petite victoire, poing levé",
    }
)
HEAD = ("nod", "shake_head")
SIDES = ("auto", "left", "right")
CHOICES = {
    **PILOTS,
    "nod": "acquiescer",
    "shake_head": "faire non de la tête",
    "none": "sans geste marqué",
    "keep": "prolonger la pose en cours",
}
GESTURE_QUESTION = "jade_gesture"
SIDE_QUESTION = "jade_side"
GUIDE = (
    "Décide du geste de Jade selon ce qu’elle fait dans cet échange et le ton demandé ou choisi. "
    "Prends spontanément l’initiative quand le geste ajoute du sens. Varie, laisse aussi des temps calmes. "
    "Respecte une demande de geste, distingue citation et action. Ne déduis aucun geste automatiquement "
    "d’une émotion. Si les mots sont incomplets, attends."
)
SIDE_GUIDE = "Côté explicitement demandé du point de vue de Jade, sinon auto."
VOCABULARY = ", ".join(f"{key} ({label})" for key, label in CHOICES.items())
MOBILE_PROMPT = (
    "\nPour ce tour, renseigne les trois champs du préfixe. Si le harnais impose le ton, "
    "garde son intention. Choisis indépendamment geste et côté, sans variante faciale. "
    + GUIDE
    + " "
    + VOCABULARY
    + ". "
    + SIDE_GUIDE
    + " Valeurs auto, left, right. Si tu restes posée, choisis none|auto. "
    "Si tu as déjà déclenché body_motion, choisis none pour éviter une seconde lecture. "
    "Ne prétends pas avoir été vue sans confirmation du lecteur."
)


@dataclass(frozen=True)
class Gesture:
    value: str
    side: str = "auto"

    def __post_init__(self):
        if type(self.value) is not str or self.value not in CHOICES or self.side not in SIDES:
            raise ValueError("invalid gesture")

    def payload(self):
        return {"gesture": {"value": self.value, "side": self.side}}


def select_gesture(value, side="auto"):
    # Invalid or absent motion metadata must never suppress speech or a valid face.
    if type(value) is str and value in CHOICES and value != "none" and side in SIDES:
        return Gesture(value, side)
    return None


def gesture_fields(source):
    gesture = getattr(source, "gesture", None)
    return gesture.payload() if isinstance(gesture, Gesture) else {}


def questions():
    return [
        {
            "type": "choice",
            "name": GESTURE_QUESTION,
            "instructions": GUIDE + " Dans ce cas choisis none.",
            "choices": [{"value": value, "description": text} for value, text in CHOICES.items()],
        },
        {
            "type": "choice",
            "name": SIDE_QUESTION,
            "instructions": SIDE_GUIDE,
            "choices": [
                {"value": value, "description": text}
                for value, text in zip(SIDES, ("libre", "gauche de Jade", "droite de Jade"))
            ],
        },
    ]
