"""Explicit, verified-owner feedback with typed, reversible style preferences.

No free-form prompt injection, training, permission changes or forced Core.
Only deterministic recognized requests produce a mutation. Other conversation
continues normally, including quoted examples and ambiguous feedback.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
import unicodedata

from .memory_time import utc_now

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
    from .memory_store import identity_of
    key = identity_of(incoming)
    owner = key and db.execute("""
        SELECT 1 FROM identities actor JOIN identities owner
        ON actor.person_id=owner.person_id
        WHERE actor.platform=? AND actor.account_id=?
          AND owner.platform='microphone' AND owner.account_id='goldaj'
    """, key).fetchone()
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
        fingerprint = hashlib.sha256(repr((*key, incoming.platform, incoming.channel, msgid)).encode()).hexdigest()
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
