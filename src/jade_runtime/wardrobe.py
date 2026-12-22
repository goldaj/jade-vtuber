"""What the r21 renderer shows. The client sends identifiers, never prose or images."""
from __future__ import annotations

from dataclasses import dataclass, replace
import json

SLOTS = {
    "outfit": "Tenue", "shoes": "Chaussures", "hair": "Coupe", "decoration": "Barrettes", "jewels": "Bijoux",
    "top": "Hauts", "bottom": "Bas", "layers": "Détails",
}
# The same choices and visual details as the v59 artwork. Local is a replaceable
# texture, so its appearance cannot be inferred from its underlying mesh.
_ITEMS = {
    "outfit": {
        "green": ("Robe verte", "robe vert menthe évasée à fleurs blanches et jaunes, manches courtes"),
        "gothic": ("Robe rétro gothique", "robe noire brodée de roses, manches bouffantes, ceinture et liseré rouges"),
        "winter": ("Cozy hiver", "gilet torsadé sauge à marguerite, haut crème, pantalon de flanelle à carreaux et nœud rouge"),
        "rose": ("Rose poudré", "cache-cœur en maille rose sur caraco ivoire, nœud framboise et jupe brodée"),
        "base": ("Sous-vêtements", "parure sauge à marguerites"),
        "local": ("Local", "variante locale, aspect inconnu"),
    },
    "top": {
        "green": ("Haut fleuri", "haut vert menthe à marguerites, manches courtes"),
        "gothic": ("Haut rétro", "corsage noir à broderies et manches bouffantes"),
        "winter": ("Pull crème", "maille gaufrée crème à petits boutons rouges"),
        "rose": ("Caraco ivoire", "bretelles et décolleté en broderie anglaise"),
        "base": ("Brassière sauge", "fines bretelles et petite marguerite"),
        "local": ("Haut Local", "aspect à vérifier sur la variante active"),
    },
    "bottom": {
        "green": ("Jupe fleurie", "jupe menthe évasée à grandes fleurs blanches et jaunes"),
        "gothic": ("Jupe rétro", "jupe noire brodée de roses, liseré rouge"),
        "winter": ("Pantalon flanelle", "pantalon ample à carreaux brique et nœud rouge"),
        "rose": ("Jupe brodée", "jupe ivoire évasée à festons et petits boutons de rose"),
        "base": ("Culotte sauge", "petite marguerite au centre"),
        "local": ("Bas Local", "aspect à vérifier sur la variante active"),
    },
    "layers": {
        "wrap": ("Cache-cœur rose", "maille rose ajourée à manches longues bouffantes"),
        "ribbon": ("Nœud de taille", "ruban framboise à deux pans sur le côté"),
        "socks": ("Socquettes ivoire", "volant brodé aux chevilles, caché sous un pantalon"),
        "cardigan": ("Gilet sauge", "gilet torsadé ouvert, poches et marguerite"),
        "belt": ("Ceinture rubis", "fine ceinture rouge, boucle argentée"),
        "tights": ("Collants noirs", "voile sombre sur les jambes, caché sous un pantalon"),
    },
    "shoes": {
        "green": ("Salomés menthe", "souliers vert menthe à bride"),
        "gothic": ("Bottines noires", "bottines noires à lacets"),
        "winter": ("Chaussons", "chaussons duveteux crème"),
        "rose": ("Ballerines roses", "ballerines vieux rose à petits nœuds"),
        "base": ("Pieds nus", ""),
    },
    "hair": {
        "classic": ("Longs ébouriffés", "cheveux verts longs et dégradés, mèches claires aux pointes"),
        "floral-long-bob": ("Carré long", "carré vert aux épaules, pointes claires"),
    },
    "decoration": {
        "none": ("Sans barrette", ""),
        "daisy": ("Marguerite sauge", "barrette à marguerite blanche sur un nœud sauge"),
        "rose": ("Marguerite rose", "barrette à marguerite blanche sur un nœud rose"),
    },
    "jewels": {
        "none": ("Sans bijoux", ""),
        "drops": ("Boucles rubis", "deux pendants rouges en goutte aux oreilles"),
        "brooch": ("Broche rubis", "pierre rouge en goutte au décolleté"),
        "set": ("Parure rubis", "boucles et broche rubis assorties"),
    },
}
_AUTO = {"shoes", "jewels", "decoration"}
_PAIRS = (("wrap", "cardigan"), ("ribbon", "belt"))
_BASE = frozenset(("outfit", "shoes", "hair", "jewels"))
_LEGACY = _BASE | {"local", "section", "proposal"}
_MIX = _LEGACY | {"top", "bottom", "layers"}
_JEWELS = ("drops", "brooch")
_EXTRAS = (*_ITEMS["layers"], *_JEWELS)


def preset(outfit):
    layers = {"rose": ("wrap", "ribbon", "socks"), "winter": ("cardigan",), "gothic": ("belt", "tights")}.get(outfit, ())
    return dict(outfit=outfit, top=outfit, bottom=outfit, layers=layers)


def _selection(raw, allowed, *, check_pairs=True):
    if (type(raw) is not list or len(raw) > len(allowed) or any(type(i) is not str or i not in allowed for i in raw)
            or len(set(raw)) != len(raw)):
        raise ValueError("invalid dressing accessories")
    if check_pairs and any(a in raw and b in raw for a, b in _PAIRS):
        raise ValueError("two pieces in the same slot")
    return tuple(i for i in allowed if i in raw)


@dataclass(frozen=True)
class Wardrobe:
    outfit: str
    shoes: str
    hair: str
    jewels: str | tuple[str, ...]
    local: bool
    section: str
    proposal: tuple[str, str] | None
    top: str = ""
    bottom: str = ""
    layers: tuple[str, ...] = ()
    decoration: str = ""  # An older phone has no independent hair clip.

    @classmethod
    def parse(cls, raw):
        if (type(raw) is not dict or raw.keys() not in (_LEGACY, _MIX, _MIX | {"decoration"}) or type(raw["local"]) is not bool
                or type(raw["section"]) is not str or raw["section"] and raw["section"] not in SLOTS):
            raise ValueError("invalid dressing state")
        mixed = "top" in raw
        fields = (SLOTS.keys() & raw.keys()) if mixed else _BASE
        if raw["section"] and raw["section"] not in fields:
            raise ValueError("invalid dressing section")

        def valid(slot, key):
            return (type(slot) is str and slot in fields and type(key) is str
                    and (key in _ITEMS[slot] or (slot in _AUTO and key == "auto"))
                    and (key != "local" or raw["local"]))

        values = raw.copy()
        for slot in fields:
            if mixed and slot == "layers":
                values[slot] = _selection(raw[slot], _ITEMS[slot])
            elif mixed and slot == "jewels" and raw[slot] != "auto":
                values[slot] = _selection(raw[slot], _JEWELS)
            elif not valid(slot, raw[slot]):
                raise ValueError("invalid clothing selection")
        proposal = raw["proposal"]
        if proposal is not None:
            if (type(proposal) is not list or len(proposal) != 2 or not valid(*proposal)
                    or mixed and proposal[0] == "jewels" and proposal[1] not in _JEWELS):
                raise ValueError("invalid clothing suggestion")
            values["proposal"] = tuple(proposal)
        return cls(**values)

    def effective(self):
        """Resolve defaults once. Item-by-item changes keep the preset's automatic pair."""
        shoes = self.shoes
        if shoes == "auto":
            shoes = "base" if self.outfit == "local" else self.outfit
        jewels = self.jewels
        if jewels == "auto":
            jewels = "set" if self.outfit == "gothic" else "none"
        return shoes, jewels

    def pieces(self):
        shoes, jewels = self.effective()
        result = preset(self.outfit)
        if self.top:
            result.update(top=self.top, bottom=self.bottom, layers=self.layers)
        elif shoes != "gothic" and self.outfit == "gothic":
            # 2.5 only drew the original stockings with boots.
            result["layers"] = ("belt",)
        if isinstance(jewels, str):
            jewels = {"set": _JEWELS, "none": ()}.get(jewels, (jewels,))
        clip = self.decoration or ("daisy" if self.hair == "floral-long-bob" else "none")
        if clip == "auto":
            clip = "rose" if self.outfit == "rose" else "none"
        return dict(**result, shoes=shoes, hair=self.hair, jewels=jewels, decoration=clip)

    def appearance(self):
        """Compare a legacy preset and a composition by their actual rendered pieces."""
        def visible(view):
            pieces = view.pieces()
            pieces.pop("outfit")  # The preset supplies defaults, it is not an extra layer.
            return pieces
        return visible(self), self.proposal, visible(self.preview()) if self.proposal else None

    def labels(self):
        if not self.top:
            shoes, jewels = self.effective()
            ids = dict(outfit=self.outfit, shoes=shoes, hair=self.hair, jewels=jewels)
            return {slot: _ITEMS[slot][key][0] for slot, key in ids.items()}
        pieces = self.pieces()
        result = {slot: _ITEMS[slot][pieces[slot]][0] for slot in ("top", "bottom", "shoes", "hair")}
        if self.decoration:
            result["decoration"] = _ITEMS["decoration"][pieces["decoration"]][0]
        for slot, empty in (("layers", "Sans accessoires"), ("jewels", "Sans bijoux")):
            result[slot] = ", ".join(_ITEMS[slot][key][0] for key in pieces[slot]) or empty
        return result

    def local_part(self):
        """Only describe the parts actually drawn with this PC's material."""
        p = self.pieces()
        top, bottom = p["top"] == "local", p["bottom"] == "local"
        return "outfit" if top and bottom else "top" if top else "bottom" if bottom else None

    def change(self, slot, item):
        """The r21 picker replaces one piece or the full preset, never a suggestion."""
        if slot not in ("outfit", "top", "bottom") or item not in _ITEMS[slot]:
            raise ValueError("invalid dressing change")
        if item == "local" and not self.local:
            raise LookupError("local unavailable")
        if slot == "outfit":
            return replace(self, **preset(item), proposal=None)
        look = replace(self, **{slot: item}, proposal=None)
        if look.outfit == "local" and not look.local_part():
            return replace(look, outfit="base")
        return look

    def compose(self, slot, item):
        """One intent can describe several pieces. Resolve it fully before asking the renderer."""
        if slot == "proposal":
            if not self.proposal or self.proposal[0] == "hair":
                raise ValueError("no clothing proposal")
            return self.preview()
        if slot == "look":
            patch = json.loads(item)
        elif slot in ("add", "remove"):
            patch = {slot: [item]}
        elif slot in ("layers", "jewels") and item in _EXTRAS:
            patch = {"add": [item]}
        else:
            patch = {slot: [] if slot in ("layers", "jewels") and item == "none" else item}
        if (type(patch) is not dict or not patch or
                patch.keys() - {"outfit", "top", "bottom", "layers", "shoes", "jewels", "decoration", "add", "remove"}):
            raise ValueError("invalid dressing request")
        look = replace(self, proposal=None)
        for field in ("outfit", "top", "bottom"):
            if field in patch:
                look = look.change(field, patch[field])
        if "decoration" in patch:
            if not self.decoration or patch["decoration"] not in (*_ITEMS["decoration"], "auto"):
                raise ValueError("unknown or unsupported hair accessory")
            look = replace(look, decoration=patch["decoration"])
        if "shoes" in patch:
            if patch["shoes"] not in (*_ITEMS["shoes"], "auto"):
                raise ValueError("unknown shoes")
            look = replace(look, shoes=patch["shoes"])
        if "layers" in patch:
            look = replace(look, layers=_selection(patch["layers"], _ITEMS["layers"]))
        if "jewels" in patch:
            gems = patch["jewels"]
            look = replace(look, jewels="auto" if gems == "auto" else _selection(gems, _JEWELS))
        add = _selection(patch.get("add", []), _EXTRAS)
        # Two competing pieces may both be *removed* in a single request.
        remove = _selection(patch.get("remove", []), _EXTRAS, check_pairs=False)
        replaced = {a if b in add else b for a, b in _PAIRS if a in add or b in add}
        if set(add).intersection(remove):
            raise ValueError("conflicting changes")
        for field, options in (("layers", _ITEMS["layers"]), ("jewels", _JEWELS)):
            if any(k in options for k in (*add, *remove)):
                worn = look.pieces()[field]
                chosen = tuple(k for k in options if (k in worn or k in add) and k not in remove and k not in replaced)
                look = replace(look, **{field: chosen})
        return look

    def fit_key(self):
        gems = self.jewels if isinstance(self.jewels, str) else ",".join(sorted(self.jewels))
        fields = (self.outfit, self.top, self.bottom, ",".join(sorted(self.layers)), self.shoes, gems)
        return "/".join((*fields, self.decoration) if self.decoration else fields)

    def preview(self):
        if not self.proposal:
            return None
        slot, key = self.proposal
        if self.top and slot in ("outfit", "top", "bottom"):
            return self.change(slot, key)
        if self.top and slot in ("layers", "jewels"):
            selected = self.pieces()[slot]
            return self.compose("remove" if key in selected else "add", key)
        return replace(self, **{slot: key}, proposal=None)

    def suggested(self):
        if not self.proposal:
            return None
        slot, key = self.proposal
        result = {"category": SLOTS[slot], "item": "Avec la tenue" if key == "auto" else _ITEMS[slot][key][0],
                  "would_wear": self.preview().labels()}
        if self.top and slot in ("layers", "jewels"):
            result["action"] = "retirer" if key in self.pieces()[slot] else "ajouter"
        return result

    def describe(self, local_card=None):
        catalogue = catalog(local_card, local=self.local, mixed=bool(self.top))
        result = {"wearing": self.labels(), "proposal": self.suggested(),
                "with_outfit": [SLOTS[k] for k in SLOTS if getattr(self, k) == "auto"],
                "browsing": SLOTS.get(self.section), "catalogue": catalogue}
        if local_card and (part := self.local_part()):
            result["visible_local"] = local_card[part]
        if local_card and self.proposal and (part := self.preview().local_part()) and part != self.local_part():
            result["proposal"]["would_show_local"] = local_card[part]
        p = self.pieces()
        if any(p[k] in ("base", "local") for k in ("top", "bottom")):
            result["attitude"] = ("Si le sujet s’y prête, sois un peu plus timide et réceptive à ses remarques. "
                                  "Reste naturelle, sans insister ni ramener la discussion à ta tenue.")
        return result


def catalog(local_card=None, *, local=False, mixed=True):
    def available(slot, key):
        if key == "local" and not local:
            return False
        return not mixed or slot != "jewels" or key in _JEWELS

    details = local_card or {}
    return {SLOTS[slot]: {label: details.get(slot, detail) if key == "local" else detail
                          for key, (label, detail) in entries.items() if available(slot, key)}
            for slot, entries in _ITEMS.items() if mixed or slot in _BASE}


def hint(state):
    """Short-lived facts for the current turn. Keep the full catalogue on demand."""
    if state["status"] == "ambigu":
        return "Dressing r21 · Plusieurs écrans montrent des choix différents. Ne les mélange pas."
    if state["status"] == "inconnu":
        return ""
    current = state["status"] == "rapporté"
    intro = "Tu portes " if current else f"Dernier affichage il y a {state['age_seconds']} s, "
    text = "Dressing r21 · " + intro + ", ".join(state["wearing"].values()) + "."
    if detail := state.get("visible_local"):
        text += " Détail du dessin correspondant à ces pièces · " + detail
    if current and "attitude" in state:
        text += " " + state["attitude"]
    if state.get("change_pending"):
        text += " " + state["change_pending"]
    if current and state["browsing"]:
        text += " Rayon ouvert « " + state["browsing"] + " »."
    if proposal := state["proposal"]:
        key = proposal["category"]
        how = proposal.get("action", "essayer")
        text += f" Proposition distincte ({key}) · {how} « {proposal['item']} ». Donne ton avis si pertinent."
        if detail := proposal.get("would_show_local"):
            text += " À l’essai seulement · " + detail
    return text
