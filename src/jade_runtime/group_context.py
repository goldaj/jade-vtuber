"""Conservative, transport-grounded group addressee signals.

No LLM call. Never infer cross-channel context, identity or permission from a
nickname. A reply to another person stays theirs unless Jade is explicitly
addressed. Subject snippets remain from the current authorized channel only.
"""
from __future__ import annotations

import re
import unicodedata


def speech_words(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    without_marks = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", without_marks, flags=re.UNICODE))


def reply_cue(spoken: str) -> str:
    """Keep only the expected answer type after confirmed delivery."""
    if not isinstance(spoken, str) or not spoken.strip():
        return ""
    tail = spoken[-320:].rstrip(" \t\r\n»”*\"")
    if not tail.endswith(("?", "？")):
        return "statement"
    sentence = speech_words(re.split(r"[.?!…\n]", tail[:-1])[-1])
    if re.search(r"\b(?:quand|quel jour|quelle (?:heure|date)|a quel moment|a quelle heure)\b", sentence):
        return "time"
    if re.search(r"\b(?:combien|quel nombre)\b", sentence):
        return "number"
    if re.search(r"\b(?:lequel|laquelle|quel choix|quelle option|tu preferes|tu choisis)\b", sentence):
        return "choice"
    if re.search(r"\b(?:veux tu|tu (?:veux|souhaites|confirmes|t en charges|peux)|on (?:y va|continue)|"
                 r"(?:je peux|puis je|je continue|je le fais)|ca te (?:va|convient)|d accord)\b", sentence):
        return "confirmation"
    return "question"


def conversation_closed(text: str) -> bool:
    """A self-contained resolution. A request following it is still eligible."""
    if "?" in text or "？" in text or len(text) > 160:
        return False
    return bool(re.fullmatch(
        r"(?:(?:ah|ok|merci|en fait|finalement|c est bon|non) )*"
        r"(?:(?:j ai|on a) (?:deja |enfin )?(?:trouve|compris|resolu|regle|la reponse)"
        r"|c est (?:deja )?(?:resolu|regle)|plus besoin|probleme resolu|laisse tomber)"
        r"(?: (?:merci|tout seul|tout seuls|ca marche))?", speech_words(text)))


def answers_reply(cue: str, text: str) -> bool:
    """One turn from the same participant. No free-standing trigger words."""
    if not cue or len(text) > 100 or text.startswith(("!", "/", ".")):
        return False
    words = speech_words(text)
    if re.fullmatch(r"et toi(?: (?:alors|tu en penses quoi|t en penses quoi|tu preferes quoi))?", words):
        return True
    if "?" in text or "？" in text:
        return False
    words = re.sub(r"^(?:plutot|alors|disons|je dirais|pour moi) ", "", words)
    words = re.sub(r" (?:merci|stp|s il te plait)$", "", words)
    if cue == "confirmation":
        return bool(re.fullmatch(
            r"(?:oui|ouais|non|bien sur|avec plaisir|d accord|vas y|je veux bien|carrement|je confirme|pas maintenant|volontiers)"
            r"(?: (?:vas y|continue|fais le|tout a fait|avec plaisir|carrement|bien sur|pas maintenant))?", words))
    if cue == "choice":
        return bool(re.fullmatch(
            r"(?:je (?:prends|prefere) )?(?:(?:le|la|l option|le choix) )?"
            r"(?:premiere?|deuxieme|seconde?|troisieme|derniere?|[1-9]|[ab]|les deux|aucune?)", words))
    if cue == "number":
        return bool(re.fullmatch(
            r"(?:\d{1,6}|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix)"
            r"(?: (?:fois|minutes?|heures?|jours?|personnes?|euros?))?", words))
    if cue == "time":
        day = (r"(?:(?:aujourd hui|demain|apres demain|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)"
               r"(?: (?:matin|soir|apres midi))?|ce (?:matin|soir)|cet apres midi)")
        minute = r"(?: (?:et quart|et demie?|moins le quart|dix|quinze|vingt|trente|quarante cinq|[0-5]?\d))?"
        hour = (r"(?:a |vers )?(?:(?:[01]?\d|2[0-3])(?: ?h[0-5]\d|(?: ?h| heures?)?" + minute + r")|"
                r"(?:(?:une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze) heures?|midi|minuit)"
                + minute + r")")
        return bool(re.fullmatch(rf"{day}(?: {hour})?|{hour}", words))
    return False


def confirm_voice_delivery(bridge, source, spoken):
    """Offer the reply type to the Discord bridge, preserving legacy players."""
    if callable(getattr(type(bridge), "mark_dialogue_played", None)):
        return bridge.mark_dialogue_played(source, reply_cue(spoken))
    mark = getattr(bridge, "mark_voice_reply_played", None)
    return mark(source) if callable(mark) else False


def voice_addressee(text: str, members=(), *, speaker=None) -> str:
    """Distinguish a vocative from a mention. Unknown stays in group sampling."""
    if not isinstance(text, str) or not text.strip():
        return "group"
    phrase = text.casefold().strip(" \t\r\n«»\"")
    # Name at the beginning, after a short greeting or as a detached ending.
    # Do not mistake "Tu connais Jade ?" for "Tu viens, Jade ?".
    lead = re.sub(r"^(?:salut|bonjour|coucou|hey|dis|alors|et toi|bonsoir|merci|ok|euh)\b[\s,!:;-]*",
                  "", phrase, count=1)

    def called(name):
        if not name or len(name) > 48:
            return False
        escaped = re.escape(name)
        if re.search(r"[,!?:]\s*" + escaped + r"[\s.!?…]*$", phrase):
            return True
        if not lead.startswith(name):
            return False
        tail = lead[len(name):]
        if re.match(r"^\s*(?:$|[,!?…:.-])", tail):
            return True
        # Preserve direct requests even with an unfamiliar imperative.
        # A third-person attribution remains eligible for normal sampling.
        return bool(tail[0].isspace() and not re.match(
            r"^\s+(?:a|est|avait|était|va|sera|nous a|m['’]a|vient de|elle|lui|"
            r"pense que|dit que|parle de|ne veut|n['’]est|s['’]est)\b", tail))

    if called("jade"):
        return "jade"
    others = members if isinstance(members, (list, tuple)) else ()
    for member in others:
        if getattr(member, "id", None) == speaker:
            continue
        name = getattr(member, "display_name", None)
        if isinstance(name, str) and len(name.strip()) >= 3 and called(name.strip().casefold()):
            return "other"
    return "group"


def addressed_to_other(message, *, own_user_id=None, bot_name="Jade") -> bool:
    text = getattr(message, "content", "")
    if not isinstance(text, str) or not text.strip():
        return False
    if getattr(message, "guild", None) is None:
        return False
    named = bool(re.search(r"(?<!\w)" + re.escape(bot_name) + r"(?!\w)",
                           text, re.IGNORECASE))
    mentions = getattr(message, "mentions", ()) or ()
    own_mentioned = own_user_id is not None and any(
        getattr(user, "id", None) == own_user_id for user in mentions)
    # A direct call to Jade overrides a third-party mention.
    if named or own_mentioned:
        return False
    if any(type(getattr(user, "id", None)) is int
           and getattr(user, "id") != own_user_id for user in mentions):
        return True
    reference = getattr(message, "reference", None)
    resolved = getattr(reference, "resolved", None)
    author_id = getattr(getattr(resolved, "author", None), "id", None)
    return (type(author_id) is int and author_id > 0
            and author_id != own_user_id)


def local_group_context(message, selected, *, max_chars=600) -> str:
    """The same channel's bounded text, not another person's private history."""
    if getattr(message, "guild", None) is None:
        return ""
    recent = getattr(selected, "context", ()) or ()
    lines = [str(x)[:240] for x in recent[-4:] if isinstance(x, str)]
    return "\n".join(lines)[-max_chars:]
