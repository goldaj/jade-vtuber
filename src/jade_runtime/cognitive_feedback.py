"""Explicit, verified-owner feedback with typed, reversible style preferences.

No free-form prompt injection, training, permission changes or forced Core.
Recognized owner requests may apply immediately. A model can map natural language
to the same finite rule schema; ambiguous requests need a separate human confirmation.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
import time
import unicodedata

from .memory_time import utc_now
from .disclosure import contains_secret

STYLES = {
    "concision": {"courte": "réponses plus concises", "normale": "longueur habituelle",
                  "detaillee": "réponses plus détaillées dans les limites de sortie"},
    "humour": {"moins": "moins de plaisanteries", "normal": "humour habituel",
               "plus": "davantage d'humour lorsque pertinent"},
    "ton": {"direct": "ton direct", "equilibre": "ton équilibré", "doux": "ton plus doux"},
    "registre": {"familier": "registre familier", "neutre": "registre neutre", "formel": "registre formel"},
    "exemples": {"oui": "exemples utiles lorsque possible", "non": "éviter les exemples non demandés",
                 "auto": "exemples selon pertinence"},
}
SCOPES = {"global": "toute conversation", "technique": "sujets techniques",
          "creatif": "écriture et création", "quotidien": "conversation quotidienne"}
_NATURAL = (
    (r"(?:sois|tu sois|reponds|tu repondes) (?:plus (?:concise|brieve)|plus brievement|avec des reponses (?:plus )?courtes)", "concision", "courte"),
    (r"(?:sois|tu sois|reponds|tu repondes) (?:plus detaillee|plus en detail|avec des reponses (?:plus )?detaillees)", "concision", "detaillee"),
    (r"(?:fais|tu fasses|utilise|tu utilises) (?:moins d humour|moins de blagues|moins de plaisanteries)", "humour", "moins"),
    (r"(?:fais|tu fasses|utilise|tu utilises) (?:plus d humour|plus de blagues|plus de plaisanteries)", "humour", "plus"),
    (r"(?:sois|tu sois) plus directe", "ton", "direct"),
    (r"(?:sois|tu sois) plus douce", "ton", "doux"),
    (r"(?:sois|tu sois) plus familiere", "registre", "familier"),
    (r"(?:sois|tu sois) plus formelle", "registre", "formel"),
    (r"(?:donne|tu donnes|ajoute|tu ajoutes) (?:plus d exemples|des exemples)", "exemples", "oui"),
    (r"(?:evite|tu evites) les exemples", "exemples", "non"),
)
_HELP = ("Corrections durables possibles : !jade-correction liste ; "
         "!jade-correction <concision|humour|ton|registre|exemples> <valeur> [global|technique|creatif|quotidien] ; "
         "!jade-correction annuler <clé> [portée] ; !jade-correction effacer <clé> [portée].")


def _normalize(text):
    folded = unicodedata.normalize("NFKD", text.casefold())
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return " ".join(folded.replace("'", " ").replace("’", " ").strip().rstrip(" .!?").split())


@dataclass(frozen=True)
class FeedbackRequest:
    operation: str
    key: str = ""
    value: str = ""
    scope: str = "global"
    explicit: bool = True


def parse_feedback(text: str) -> FeedbackRequest | None:
    if not isinstance(text, str) or not text.strip() or len(text) > 400:
        return None
    raw = text.strip()
    if raw.casefold().startswith("!jade-correction"):
        tokens = _normalize(raw).split()
        if not tokens or tokens[0] != "!jade-correction":
            return None
        args = tokens[1:]
        if args == ["liste"]:
            return FeedbackRequest("list")
        if len(args) in (2, 3) and args[0] in ("annuler", "effacer"):
            scope = args[2] if len(args) == 3 else "global"
            if args[1] in STYLES and scope in SCOPES:
                return FeedbackRequest("undo" if args[0] == "annuler" else "forget", args[1], scope=scope)
        if len(args) in (2, 3) and args[0] in STYLES:
            scope = args[2] if len(args) == 3 else "global"
            if args[1] in STYLES[args[0]] and scope in SCOPES:
                return FeedbackRequest("set", args[0], args[1], scope)
        return FeedbackRequest("help")
    if any(c in raw for c in ('"', "«", "»", "\n", ";", "`")):
        return None
    normalized = _normalize(raw)
    # Natural voice turns often begin with a direct address to Jade.
    normalized = re.sub(r"^jade[, ]+\s*", "", normalized)
    # Durable intent must be explicit, not a one-off request for the next answer.
    match = re.fullmatch(
        r"(?:(?:c etait (?:bien|trop long)|c est bien)[,:] ?)?"
        r"(?:desormais|dorenavant|a l avenir|a partir de maintenant|je prefere que)"
        r"[, ]+(.+)", normalized)
    if not match:
        return None
    for pattern, key, value in _NATURAL:
        if re.fullmatch(pattern, match[1]):
            return FeedbackRequest("set", key, value, explicit=False)
    return None


def tool_feedback_request(operation, target, value):
    """Finite, typed vocabulary. No model-supplied free-form instructions."""
    if operation not in ("set", "undo", "forget") or not isinstance(target, str):
        return None
    parts = target.split(".")
    if len(parts) != 2:
        return None
    key, scope = parts
    if key not in STYLES or scope not in SCOPES:
        return None
    if (operation == "set" and value not in STYLES[key]) or (operation != "set" and value != ""):
        return None
    return FeedbackRequest(operation, key, value, scope)


def feedback_catalog():
    return {"keys": STYLES, "scopes": SCOPES}


def _human_text(text):
    if not isinstance(text, str) or len(text) > 4000 or contains_secret(text):
        return ""
    # No quoted example, code block, or compound multi-line command.
    if any(c in text for c in ('"', "«", "»", "\n", ";", "\x60")):
        return ""
    text = _normalize(text).replace("-", " ")
    return re.sub(r"^jade[, ]+\s*", "", text)


def explicit_supervised_set(text):
    """The actual human explicitly requests registration, not a quoted example.

    The model maps the content only to the finite style vocabulary.
    A vague reference, ordinary feedback, or removal request needs confirmation.
    """
    text = _human_text(text)
    if not text:
        return False
    return bool(re.fullmatch(
        r"(?:(?:peux tu|pourrais tu|est ce que tu peux|je veux que tu|j aimerais que tu) )?"
        r"(?:ajoute|ajouter|ajoutes|rajoute|rajouter|rajoutes|enregistre|enregistrer|enregistres|inscris|inscrire|"
        r"inscrives|note|noter|notes|memorise|memoriser|memorises)"
        r"(?: (?:une|la|cette) (?:nouvelle )?correction| un (?:nouvel )?element)?"
        r" (?:dans|a) (?:ton|tes|ta) "
        r"(?:apprentissage supervise|entrainement supervise|corrections supervisees|"
        r"regles de style|regles supervisees|registre de corrections)"
        r"(?: la regle suivante| le fait| l element suivant)?\s*(?:que\b|:)\s*\S.*", text))


def feedback_confirmation(text):
    text = _human_text(text)
    if re.fullmatch(r"(?:oui[, ]+)?(?:je confirme (?:cette|la) correction|"
                    r"(?:enregistre|applique|valide) (?:cette|la) correction)", text):
        return "confirm"
    if re.fullmatch(r"(?:non[, ]+)?(?:annule (?:cette|la) proposition|"
                    r"n enregistre pas (?:cette|la) correction)", text):
        return "cancel"
    return None


def verified_feedback_owner(db, incoming):
    from .memory_store import identity_of
    key = identity_of(incoming)
    return key if key and db.execute("""
        SELECT 1 FROM identities actor JOIN identities owner
        ON actor.person_id=owner.person_id
        WHERE actor.platform=? AND actor.account_id=?
          AND owner.platform='microphone' AND owner.account_id='goldaj'
    """, key).fetchone() else None


def feedback_fingerprint(incoming, key):
    msgid = str(getattr(incoming, "message_id", ""))[:128]
    return (hashlib.sha256(repr((*key, incoming.platform, incoming.channel, msgid)).encode()).hexdigest()
            if msgid else None)


def feedback_scope(incoming, key):
    return hashlib.sha256(repr((*key, incoming.platform, incoming.channel,
        incoming.voice_session_id, incoming.conversation_id, incoming.stream_session_id)).encode()).hexdigest()


def _rule_baseline(db):
    # Include the ordered history, not just its active values, so a change and
    # undo cannot revive an earlier stale confirmation.
    rows = db.execute("SELECT id,rule_key,scope,value,operation FROM cognitive_rules ORDER BY id").fetchall()
    sequence = db.execute("SELECT seq FROM sqlite_sequence WHERE name='cognitive_rules'").fetchone()
    return hashlib.sha256(repr((sequence[0] if sequence else 0,
                               [tuple(row) for row in rows])).encode()).hexdigest()


def _describe(request):
    if request.operation == "set":
        return STYLES[request.key][request.value] + " (" + SCOPES[request.scope] + ")"
    return ("annuler la dernière correction" if request.operation == "undo" else
            "effacer la correction et son historique") + " : " + request.key + " (" + SCOPES[request.scope] + ")"


def discard_pending(db, incoming):
    key = verified_feedback_owner(db, incoming)
    if key is not None:
        db.execute("DELETE FROM cognitive_feedback_pending WHERE source_scope=?",
                   (feedback_scope(incoming, key),))


def propose_or_apply_feedback(db, incoming, request, *, valid, now=None):
    """Run inside the identity transaction. Only the original human turn authorizes."""
    now = time.time() if now is None else now
    key = verified_feedback_owner(db, incoming)
    if key is None:
        return {"status": "refusé", "reason": "owner_not_verified"}
    fingerprint = feedback_fingerprint(incoming, key)
    if not fingerprint or not valid():
        return {"status": "refusé", "reason": "unverified_turn"}
    if contains_secret(incoming.text):
        return {"status": "refusé", "reason": "secret_detected"}
    parsed = parse_feedback(incoming.text)
    exact = parsed is not None and (parsed.operation, parsed.key, parsed.scope, parsed.value) == (
        request.operation, request.key, request.scope, request.value)
    direct = exact or (parsed is None and request.operation == "set" and explicit_supervised_set(incoming.text))
    if direct:
        if db.execute("SELECT 1 FROM cognitive_feedback_events WHERE event_hash=?", (fingerprint,)).fetchone():
            return {"status": "refusé", "reason": "event_already_used"}
        result = apply_feedback(db, incoming, request)
        discard_pending(db, incoming)
        return {"status": "enregistré" if result.changed else "inchangé",
                "changed": result.changed, "message": result.text}
    source = feedback_scope(incoming, key)
    db.execute("DELETE FROM cognitive_feedback_pending WHERE expires<=?", (now,))
    previous = db.execute("SELECT * FROM cognitive_feedback_pending WHERE source_scope=?", (source,)).fetchone()
    if db.execute("SELECT 1 FROM cognitive_feedback_events WHERE event_hash=?", (fingerprint,)).fetchone():
        if (previous is None or previous["event_hash"] != fingerprint or
                (previous["operation"], previous["rule_key"], previous["rule_scope"], previous["value"]) !=
                (request.operation, request.key, request.scope, request.value)):
            return {"status": "refusé", "reason": "event_already_used"}
    else:
        if previous is None and db.execute("SELECT count(*) FROM cognitive_feedback_pending").fetchone()[0] >= 16:
            return {"status": "limite_atteinte"}
        db.execute("INSERT INTO cognitive_feedback_events VALUES(?,?)", (fingerprint, utc_now()))
        db.execute("""INSERT INTO cognitive_feedback_pending
            (source_scope,event_hash,operation,rule_key,rule_scope,value,baseline,expires)
            VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(source_scope) DO UPDATE SET
            event_hash=excluded.event_hash,operation=excluded.operation,rule_key=excluded.rule_key,
            rule_scope=excluded.rule_scope,value=excluded.value,baseline=excluded.baseline,expires=excluded.expires""",
            (source, fingerprint, request.operation, request.key, request.scope, request.value,
             _rule_baseline(db), now + 300))
    return {"status": "confirmation_requise", "changed": False, "proposal": _describe(request),
            "message": "Je propose : " + _describe(request) +
                       ". Pour confirmer, dis « Oui, enregistre cette correction. » Rien n'a encore été enregistré."}


def confirm_pending_feedback(db, incoming, decision, *, valid, now=None):
    now = time.time() if now is None else now
    key = verified_feedback_owner(db, incoming)
    if key is None:
        return FeedbackResult("Seul le propriétaire authentifié peut valider une correction durable.")
    if not valid():
        return FeedbackResult("Correction non appliquée : demande expirée.")
    fingerprint = feedback_fingerprint(incoming, key)
    if not fingerprint or db.execute("SELECT 1 FROM cognitive_feedback_events WHERE event_hash=?",
                                     (fingerprint,)).fetchone():
        return FeedbackResult("Cette confirmation n'est pas nouvelle.")
    source = feedback_scope(incoming, key)
    pending = db.execute("SELECT * FROM cognitive_feedback_pending WHERE source_scope=?", (source,)).fetchone()
    if pending is None:
        db.execute("INSERT INTO cognitive_feedback_events VALUES(?,?)", (fingerprint, utc_now()))
        return FeedbackResult("Je n'ai pas de correction en attente sur ce canal.")
    if pending["event_hash"] == fingerprint:
        return FeedbackResult("Une confirmation humaine distincte est nécessaire.")
    db.execute("DELETE FROM cognitive_feedback_pending WHERE source_scope=?", (source,))
    if decision == "cancel":
        db.execute("INSERT INTO cognitive_feedback_events VALUES(?,?)", (fingerprint, utc_now()))
        return FeedbackResult("Proposition annulée. Aucune correction modifiée.")
    if pending["expires"] <= now or pending["baseline"] != _rule_baseline(db):
        db.execute("INSERT INTO cognitive_feedback_events VALUES(?,?)", (fingerprint, utc_now()))
        return FeedbackResult("La proposition a expiré ou mes règles ont changé. Reformule la correction.")
    request = tool_feedback_request(pending["operation"], pending["rule_key"] + "." + pending["rule_scope"],
                                    pending["value"])
    if request is None:
        return FeedbackResult("Correction invalide. Aucune modification.")
    return apply_feedback(db, incoming, request)


def create_feedback_schema(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS cognitive_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT, rule_key TEXT NOT NULL,
            scope TEXT NOT NULL, value TEXT, created_at TEXT NOT NULL,
            actor_platform TEXT NOT NULL, actor_account_id TEXT NOT NULL,
            message_id TEXT NOT NULL, operation TEXT NOT NULL
        )
    """)
    db.execute("""
        CREATE INDEX IF NOT EXISTS idx_cognitive_rules_key
        ON cognitive_rules(rule_key,scope,id DESC)
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS cognitive_feedback_events (
            event_hash TEXT PRIMARY KEY, created_at TEXT NOT NULL
        )
    """)
    db.execute("""
        CREATE TABLE IF NOT EXISTS cognitive_feedback_pending (
            source_scope TEXT PRIMARY KEY, event_hash TEXT NOT NULL,
            operation TEXT NOT NULL, rule_key TEXT NOT NULL, rule_scope TEXT NOT NULL,
            value TEXT NOT NULL, baseline TEXT NOT NULL, expires REAL NOT NULL
        )
    """)


def active_rules(db) -> tuple:
    rows = db.execute("""
        SELECT r.id,r.rule_key,r.scope,r.value FROM cognitive_rules r
        JOIN (SELECT rule_key,scope,MAX(id) AS latest FROM cognitive_rules
              GROUP BY rule_key,scope) x ON r.id=x.latest
        WHERE r.value IS NOT NULL ORDER BY r.rule_key,r.scope
    """).fetchall()
    # Corrupted/unknown values fail closed, never become instructions.
    return tuple((r["id"], r["rule_key"], r["scope"], r["value"]) for r in rows
                 if r["rule_key"] in STYLES and r["scope"] in SCOPES
                 and r["value"] in STYLES[r["rule_key"]])


def render_rules(rules, *, replacement=False) -> str:
    if not rules and not replacement:
        return ""
    # No raw user text reaches this authoritative block.
    values = [f"{SCOPES[scope]} : {STYLES[key][value]}"
              for _, key, scope, value in rules]
    return ("\nRègles supervisées de style Jade (version actuelle, remplace toute règle "
            "supervisée précédente ; la portée spécifique prévaut sur globale ; "
            "respecte toujours les limites de sécurité, droits et identité stable) : "
            + (" ; ".join(values) if values else "aucune règle supervisée.") + ".")


@dataclass(frozen=True)
class FeedbackResult:
    text: str
    changed: bool = False


def apply_feedback(db, incoming, request: FeedbackRequest) -> FeedbackResult | None:
    """Caller owns BEGIN IMMEDIATE; check verified ownership in the write transaction."""
    key = verified_feedback_owner(db, incoming)
    owner = key is not None
    if request.operation == "help":
        return FeedbackResult(_HELP + " Valeurs : " + " ; ".join(
            k + "=" + "/".join(v) for k, v in STYLES.items()))
    if request.operation == "list":
        rules = active_rules(db)
        return FeedbackResult("Mes corrections actives : " + "; ".join(
            f"{k}={v} ({s})" for _, k, s, v in rules) if rules else "Aucune correction durable active.")
    if not owner:
        # A direct command cannot force a change for an unlinked speaker.
        # Natural suggestions continue into dialogue for Jade to decide.
        return FeedbackResult("Seul le propriétaire authentifié peut modifier mes règles durables.") if request.explicit else None
    if request.key not in STYLES or request.scope not in SCOPES:
        return FeedbackResult(_HELP)
    msgid = str(getattr(incoming, "message_id", ""))[:128]
    if msgid:
        fingerprint = feedback_fingerprint(incoming, key)
        if db.execute("SELECT 1 FROM cognitive_feedback_events WHERE event_hash=?",
                      (fingerprint,)).fetchone():
            return FeedbackResult("Cette correction a déjà été traitée.")
        db.execute("INSERT INTO cognitive_feedback_events VALUES(?,?)", (fingerprint, utc_now()))
    previous = db.execute("""
        SELECT value,operation FROM cognitive_rules WHERE rule_key=? AND scope=? ORDER BY id
    """, (request.key, request.scope)).fetchall()
    current = previous[-1]["value"] if previous else None
    if request.operation == "forget":
        changed = db.execute("DELETE FROM cognitive_rules WHERE rule_key=? AND scope=?",
                             (request.key, request.scope)).rowcount > 0
        return FeedbackResult("Correction effacée, y compris son historique.", changed)
    if request.operation == "undo":
        # Reconstruct the active stack, not merely the last two rows. An undo
        # consumes a set; successive undos never toggle back to an undone rule.
        stack = []
        for row in previous:
            if row["operation"] == "set" and row["value"] in STYLES[request.key]:
                stack.append(row["value"])
            elif row["operation"] == "undo" and stack:
                stack.pop()
        if not stack:
            return FeedbackResult("Aucune correction à annuler.")
        stack.pop()
        value = stack[-1] if stack else None
    elif request.operation == "set" and request.value in STYLES[request.key]:
        value = request.value
    else:
        return FeedbackResult(_HELP)
    if value == current:
        return FeedbackResult("Cette correction est déjà appliquée.")
    db.execute("""
        INSERT INTO cognitive_rules(rule_key,scope,value,created_at,actor_platform,
                                    actor_account_id,message_id,operation)
        VALUES(?,?,?,?,?,?,?,?)
    """, (request.key, request.scope, value, utc_now(), *key, msgid, request.operation))
    if value is None:
        return FeedbackResult("Correction annulée ; retour à mon style de base.", True)
    return FeedbackResult("Correction enregistrée : " + STYLES[request.key][value] +
                          " (" + SCOPES[request.scope] + ").", True)
