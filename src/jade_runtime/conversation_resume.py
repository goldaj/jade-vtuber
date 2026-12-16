"""Resume a stored turn without resubmitting a message, audio or an action."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib

from .disclosure import redact_text
from .turn_logging import observe_correlated_delivery


NO_VOICE = "[Aucune réponse vocale confirmée]"
LIVE_SUFFIX = {
    "live_interrupted": "\n[Diffusion Live interrompue ; le transcript ne prouve pas l'écoute.]",
    "live_unknown": "\n[Diffusion Live non confirmée ; le transcript ne prouve pas l'écoute.]",
}


def live_history_text(assistant):
    """Keep the original transcript storage format, including its delivery proof."""
    if not assistant:
        return NO_VOICE
    text = redact_text(assistant["text"])
    if assistant["playback"] == "drained":
        return text
    status = "live_interrupted" if assistant["status"] == "interrupted" else "live_unknown"
    return text + LIVE_SUFFIX[status]


def turn_reference(message_id):
    return hashlib.sha256(message_id.encode("utf-8")).hexdigest()[:24] if message_id else ""


@dataclass(slots=True)
class _Delivery:
    session_hash: str
    sequence: int | None
    audio_sent: bool = False
    received: bool = False
    played: bool = False


class MobileDeliveries:
    """Last 64 classic turns, local to the gateway. Never retain text or sound."""

    def __init__(self):
        self._turns: dict[str, _Delivery] = {}

    def sent_text(self, reference, session, sequence):
        if len(self._turns) >= 64:
            del self._turns[next(iter(self._turns))]
        self._turns[reference] = _Delivery(turn_reference(session), sequence)
        observe_correlated_delivery(sequence, "server_write_completed", "mobile_text", proof="mobile_writer_drained")

    def sent_audio(self, reference):
        if turn := self._turns.get(reference):
            turn.audio_sent = True
            observe_correlated_delivery(turn.sequence, "server_write_completed", "mobile_audio", proof="mobile_writer_drained")

    def confirm(self, reference, session, event):
        turn = self._turns.get(reference)
        if not turn or turn.session_hash != turn_reference(session):
            return False
        if event == "text_received" and not turn.received:
            turn.received = True
            observe_correlated_delivery(turn.sequence, "client_received", "mobile_text", proof="pwa_reply_received")
        elif event == "audio_ended" and turn.audio_sent and not turn.played:
            turn.played = True
            observe_correlated_delivery(turn.sequence, "playback_completed", "mobile_audio", proof="web_audio_ended")
        else:
            return False
        return True

    def status(self, reference):
        turn = self._turns.get(reference)
        if not turn:
            return "saved"
        if turn.played:
            return "played"
        return "received" if turn.received else "sent"


def describe_mobile_turn(row, deliveries):
    if not row:
        return {"turn": None, "status": "empty"}
    message = row["source_message_id"] or ""
    reference = turn_reference(message)
    text = row["assistant_content"]
    # A successful classic writer drain is not proof of receipt or playback.
    delivery = deliveries.status(reference)
    if message.startswith("live-"):
        delivery = "live_drained"
        if text == NO_VOICE:
            text, delivery = "", "live_pending"
        for state, suffix in LIVE_SUFFIX.items():
            if text.endswith(suffix):
                text, delivery = text.removesuffix(suffix), state
                break
    return {"status": "ok", "turn": {
        "ref": reference, "at": row["observed"], "delivery": delivery,
        "question": redact_text(row["user_content"].removeprefix("Goldaj (mobile): ")),
        "reply": redact_text(text)}}
