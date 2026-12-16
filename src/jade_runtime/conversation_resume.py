"""Resume a stored turn without resubmitting a message, audio or an action."""
from __future__ import annotations

import hashlib

from .disclosure import redact_text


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


def describe_mobile_turn(row, sent_text):
    if not row:
        return {"turn": None, "status": "empty"}
    message = row["source_message_id"] or ""
    reference = turn_reference(message)
    text = row["assistant_content"]
    # A successful classic writer drain is not proof of receipt or playback.
    delivery = "sent" if reference and reference in sent_text else "saved"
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
