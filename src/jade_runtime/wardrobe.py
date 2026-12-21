"""What the r21 renderer shows. The client sends identifiers, never prose or images."""
from __future__ import annotations

from dataclasses import dataclass, replace

SLOTS = {
    "outfit": "Tenue", "shoes": "Chaussures", "hair": "Coupe", "jewels": "Bijoux",
}
# The same choices and visual details as the v58 artwork. Local is a replaceable
# texture, so its appearance cannot be inferred from its underlying mesh.
_ITEMS = {
    "outfit": {
        "green": ("Robe verte", "robe vert menthe évasée à fleurs blanches et jaunes, manches courtes"),
        "gothic": ("Robe rétro gothique", "robe noire brodée de roses, manches bouffantes, ceinture et liseré rouges"),
        "winter": ("Cozy hiver", "gilet torsadé sauge à marguerite, haut crème, pantalon de flanelle à carreaux et nœud rouge"),
        "base": ("Sous-vêtements", "parure sauge à marguerites"),
        "local": ("Local", "variante locale, aspect inconnu"),
    },
    "shoes": {
        "green": ("Salomés menthe", "souliers vert menthe à bride"),
        "gothic": ("Bottines noires", "bottines noires à lacets"),
        "winter": ("Chaussons", "chaussons duveteux crème"),
        "base": ("Pieds nus", ""),
    },
    "hair": {
        "classic": ("Longs ébouriffés", "cheveux verts longs et dégradés, mèches claires aux pointes"),
        "floral-long-bob": ("Carré fleuri", "carré vert aux épaules avec une marguerite blanche"),
    },
    "jewels": {
        "none": ("Sans bijoux", ""),
        "drops": ("Boucles rubis", "deux pendants rouges en goutte aux oreilles"),
        "brooch": ("Broche rubis", "pierre rouge en goutte au décolleté"),
        "set": ("Parure rubis", "boucles et broche rubis assorties"),
    },
}
_AUTO = {"shoes", "jewels"}


@dataclass(frozen=True)
class Wardrobe:
    outfit: str
    shoes: str
    hair: str
    jewels: str
    local: bool
    section: str
    proposal: tuple[str, str] | None

    @classmethod
    def parse(cls, raw):
        if (type(raw) is not dict or set(raw) != SLOTS.keys() | {"local", "section", "proposal"}
                or type(raw["local"]) is not bool or type(raw["section"]) is not str
                or raw["section"] and raw["section"] not in SLOTS):
            raise ValueError("invalid dressing state")

        def valid(slot, key):
            return (type(slot) is str and slot in SLOTS and type(key) is str
                    and (key in _ITEMS[slot] or (slot in _AUTO and key == "auto"))
                    and (key != "local" or raw["local"]))

        if not all(valid(slot, raw[slot]) for slot in SLOTS):
            raise ValueError("invalid clothing selection")
        proposal = raw["proposal"]
        if proposal is not None:
            if type(proposal) is not list or len(proposal) != 2 or not valid(*proposal):
                raise ValueError("invalid clothing suggestion")
            proposal = tuple(proposal)
        return cls(**{**raw, "proposal": proposal})

    def pieces(self):
        shoes = self.shoes
        if shoes == "auto":
            shoes = "base" if self.outfit == "local" else self.outfit
        jewels = self.jewels
        if jewels == "auto":
            jewels = "set" if self.outfit == "gothic" else "none"
        return dict(outfit=self.outfit, shoes=shoes, hair=self.hair, jewels=jewels)

    def labels(self):
        return {slot: _ITEMS[slot][key][0] for slot, key in self.pieces().items()}

    def suggested(self):
        if not self.proposal:
            return None
        slot, key = self.proposal
        after = replace(self, **{slot: key})
        return {"category": SLOTS[slot], "item": "Avec la tenue" if key == "auto" else _ITEMS[slot][key][0],
                "would_wear": after.labels()}

    def describe(self):
        catalogue = {SLOTS[slot]: {label: detail for key, (label, detail) in entries.items()
                                    if key != "local" or self.local}
                     for slot, entries in _ITEMS.items()}
        return {"wearing": self.labels(), "proposal": self.suggested(),
                "with_outfit": [SLOTS[k] for k in SLOTS if getattr(self, k) == "auto"],
                "browsing": SLOTS.get(self.section), "catalogue": catalogue}


def hint(state):
    """Short-lived facts for the current turn. Keep the full catalogue on demand."""
    if state["status"] == "ambigu":
        return "Dressing r21 · Plusieurs écrans montrent des choix différents. Ne les mélange pas."
    if state["status"] == "inconnu":
        return ""
    current = state["status"] == "rapporté"
    intro = "Tu portes " if current else f"Dernier affichage il y a {state['age_seconds']} s, "
    text = "Dressing r21 · " + intro + ", ".join(state["wearing"].values()) + "."
    if current and state["browsing"]:
        text += " Rayon ouvert « " + state["browsing"] + " »."
    if proposal := state["proposal"]:
        key = proposal["category"]
        text += f" Proposition distincte ({key}) « {proposal['item']} ». Donne ton avis si pertinent."
    return text
