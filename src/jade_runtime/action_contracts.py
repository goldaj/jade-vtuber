"""Provider-neutral action metadata and future mission/routine boundaries.

Contracts only: no worker, external connector, tool execution, scheduler or
authorization is created by importing this module. The trusted executor must
always enforce its own current scope and approval.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re
from typing import Protocol

_ID = re.compile(r"[a-z][a-z0-9_.-]{1,63}")


class Risk(str, Enum):
    READ = "read"
    BODY_PRESENTATION = "body_presentation"
    LOCAL_CHANGE = "local_change"
    EXTERNAL_EFFECT = "external_effect"


@dataclass(frozen=True)
class ActionSpec:
    identifier: str
    risk: Risk
    effect: str
    requires_owner: bool
    approval_required: bool
    timeout_seconds: int
    idempotency_required: bool = True

    def __post_init__(self):
        if (not isinstance(self.identifier, str) or not _ID.fullmatch(self.identifier)
                or not isinstance(self.risk, Risk) or not isinstance(self.effect, str)
                or not 1 <= len(self.effect) <= 200
                or type(self.requires_owner) is not bool
                or type(self.approval_required) is not bool
                or type(self.idempotency_required) is not bool
                or type(self.timeout_seconds) is not int or not 1 <= self.timeout_seconds <= 300):
            raise ValueError("invalid action specification")
        if self.risk == Risk.BODY_PRESENTATION and not self.idempotency_required:
            raise ValueError("presentation changes require replay protection")
        if self.risk in (Risk.LOCAL_CHANGE, Risk.EXTERNAL_EFFECT) and not (
                self.requires_owner and self.approval_required and self.idempotency_required):
            raise ValueError("effects require explicit authority and replay protection")

    def public(self):
        return {"id": self.identifier, "risk": self.risk.value, "effect": self.effect,
                "owner_required": self.requires_owner, "approval_required": self.approval_required,
                "timeout_seconds": self.timeout_seconds,
                "idempotency_required": self.idempotency_required}


# Only the real operations registered by RuntimeActions, not future capabilities.
RUNTIME_ACTION_SPECS = (
    ActionSpec("capabilities", Risk.READ, "inventaire local des composants", False, False, 2, False),
    ActionSpec("settings", Risk.READ, "réglages déclarés", False, False, 2, False),
    ActionSpec("report_read", Risk.READ, "consulter les bilans locaux du propriétaire", True, False, 4, False),
    ActionSpec("report_run", Risk.LOCAL_CHANGE, "lancer ou gérer un bilan local sans appel fournisseur", True, True, 4),
    ActionSpec("runtime_health", Risk.READ, "mesures locales agrégées et limites observables", False, False, 2, False),
    ActionSpec("cognitive_state", Risk.READ, "révision du profil, corrections et traits actifs", False, False, 5, False),
    ActionSpec("feedback_set", Risk.LOCAL_CHANGE, "écrire une préférence comportementale libre ou typée sur demande du propriétaire", True, True, 5),
    ActionSpec("feedback_history", Risk.READ, "historique des corrections comportementales sans données d’autorité", False, False, 5, False),
    ActionSpec("feedback_undo", Risk.LOCAL_CHANGE, "annuler une correction supervisée à la demande du propriétaire", True, True, 5),
    ActionSpec("feedback_forget", Risk.LOCAL_CHANGE, "effacer une correction supervisée à la demande du propriétaire", True, True, 5),
    ActionSpec("resume_thread", Risk.READ, "reprendre le fil récent sur le support choisi", False, False, 4, False),
    ActionSpec("timeline_list", Risk.READ, "relire les jalons communs et les préférences de Jade", False, False, 4, False),
    ActionSpec("timeline_mark", Risk.LOCAL_CHANGE, "classer ou retirer un jalon sur demande du propriétaire", True, True, 4),
    ActionSpec("match_read", Risk.READ, "scores annoncés, résultats et moments à revoir", False, False, 3, False),
    ActionSpec("match_update", Risk.LOCAL_CHANGE, "tenir les scores annoncés sur demande", True, True, 3),
    ActionSpec("prediction_list", Risk.READ, "consulter les prédictions et leur bilan", False, False, 4, False),
    ActionSpec("prediction_add", Risk.LOCAL_CHANGE, "noter une prédiction explicite sur demande du propriétaire", True, True, 4),
    ActionSpec("prediction_resolve", Risk.LOCAL_CHANGE, "ajouter un constat daté à une prédiction sur demande", True, True, 4),
    ActionSpec("source_search", Risk.READ, "recherche de termes dans le code Jade versionné", False, False, 12, False),
    ActionSpec("project_search", Risk.READ, "recherche de documents des projets choisis", False, False, 12, False),
    ActionSpec("project_changes", Risk.READ, "comparaison Git de deux versions autorisées", False, False, 12, False),
    ActionSpec("source_list", Risk.READ, "chemins Git autorisés", False, False, 10, False),
    ActionSpec("source_read", Risk.READ, "extrait Git autorisé", False, False, 15, False),
    ActionSpec("source_symbols", Risk.READ, "symboles et imports Git autorisés", False, False, 15, False),
    ActionSpec("body_state", Risk.READ, "état client, pièces portées et rendus r21 du Dressing", False, False, 5, False),
    ActionSpec("wardrobe_set", Risk.BODY_PRESENTATION,
               "habiller le r21 pièce par pièce, chaussures et bijoux compris, à la demande", False, False, 2),
    ActionSpec("hairstyle_set", Risk.BODY_PRESENTATION,
               "demander une coiffure prédéfinie au rendu r21 mobile", False, False, 2),
    ActionSpec("body_motion", Risk.BODY_PRESENTATION,
               "geste, regard ou pose sur les écrans visibles", False, False, 2),
    ActionSpec("room_set", Risk.BODY_PRESENTATION,
               "choisir la chambre, la cuisine, le salon ou le dressing sur mobile", False, False, 2),
    ActionSpec("device_status", Risk.READ, "ressources du PC et dernières actions des appareils", True, False, 3, False),
    ActionSpec("device_request", Risk.LOCAL_CHANGE, "ouvrir un dossier Jade ou préparer un lien sur mobile", True, True, 4),
    ActionSpec("phone_position", Risk.READ, "position ponctuelle du téléphone actif", True, False, 12, False),
    ActionSpec("weather_status", Risk.READ, "météo Open-Meteo et décor mobile signalé", False, False, 12, False),
    ActionSpec("voice_identity", Risk.READ, "profil vocal sémantique", False, False, 2, False),
    ActionSpec("document_list", Risk.READ, "documents générés accessibles à Jade pour cet interlocuteur", False, False, 5, False),
    ActionSpec("document_read", Risk.READ, "lecture bornée du texte source d’un document généré", False, False, 5, False),
    ActionSpec("propose_setting", Risk.LOCAL_CHANGE, "proposition de réglage, effet seulement après confirmation", True, True, 5),
    ActionSpec("propose_rollback", Risk.LOCAL_CHANGE, "proposition de retour arrière, effet après confirmation", True, True, 5),
    ActionSpec("action_history", Risk.READ, "résultats des actions du canal et compte vérifiés", False, False, 5, False),
    ActionSpec("automation_status", Risk.READ, "états et résultats confirmés des missions/routines privées", True, False, 5, False),
    ActionSpec("trading_status", Risk.READ, "relevé détaillé Hyperliquid accessible en conversation", False, False, 8, False),
)


class MissionState(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    WAITING_APPROVAL = "waiting_approval"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"


_TRANSITIONS = {
    MissionState.QUEUED: {MissionState.RUNNING, MissionState.CANCELLED, MissionState.PAUSED},
    MissionState.RUNNING: {MissionState.PAUSED, MissionState.WAITING_APPROVAL, MissionState.SUCCEEDED,
                           MissionState.FAILED, MissionState.CANCELLED, MissionState.UNKNOWN},
    MissionState.PAUSED: {MissionState.QUEUED, MissionState.CANCELLED},
    MissionState.WAITING_APPROVAL: {MissionState.QUEUED, MissionState.CANCELLED},
    # A worker may have performed a non-idempotent effect before dying. It
    # cannot restart that step from UNKNOWN without an independent reconciliation.
    MissionState.UNKNOWN: {MissionState.FAILED, MissionState.SUCCEEDED, MissionState.CANCELLED},
}


def valid_transition(before: MissionState, after: MissionState) -> bool:
    return isinstance(before, MissionState) and isinstance(after, MissionState) and after in _TRANSITIONS.get(before, ())


@dataclass(frozen=True)
class MissionLimits:
    """Explicit independent cap; amounts are integer micro-euros, never floats."""
    max_steps: int
    max_seconds: int
    max_provider_calls: int
    max_cost_micros: int

    def __post_init__(self):
        values = (self.max_steps, self.max_seconds, self.max_provider_calls, self.max_cost_micros)
        if (any(type(value) is not int for value in values)
                or not 1 <= self.max_steps <= 1000 or not 1 <= self.max_seconds <= 86400
                or not 0 <= self.max_provider_calls <= 1000 or not 0 <= self.max_cost_micros <= 100_000_000):
            raise ValueError("invalid explicit mission limits")
        if self.max_provider_calls and not self.max_cost_micros:
            # Offline/local execution is represented by zero paid calls. A
            # future paid adapter must reserve a nonzero amount before execution.
            raise ValueError("provider calls require an explicit budget")


@dataclass(frozen=True)
class ActionInvocation:
    """References only; parameters stay typed and are validated by the executor.

    Scope, approval and expiry must be resolved from trusted server state, never
    from model-supplied values. The object itself conveys NO authorization.
    """
    action_id: str
    operation_id: str
    scope_id: str

    def __post_init__(self):
        if (not isinstance(self.action_id, str) or not _ID.fullmatch(self.action_id)
                or not isinstance(self.operation_id, str)
                or not re.fullmatch(r"[a-zA-Z0-9_-]{16,128}", self.operation_id)
                or not isinstance(self.scope_id, str) or not re.fullmatch(r"[a-f0-9]{64}", self.scope_id)):
            raise ValueError("invalid action invocation")


class FutureActionExecutor(Protocol):
    """No implementation or registration here; explicit verified admission first."""
    async def execute(self, invocation: ActionInvocation, parameters: dict) -> dict: ...
