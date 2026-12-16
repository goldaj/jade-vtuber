"""Bounded, in-memory Discord text participation policy.

Read normal channel traffic without making LLM requests for every message.
Direct requests are always eligible; unsolicited questions are deliberately
rare. This policy is a cheap heuristic, not an LLM relevance classifier.
"""
from __future__ import annotations

from collections import OrderedDict, deque
from dataclasses import dataclass, field, replace
import random
import re
import time

from .messages import Incoming
from .group_context import addressed_to_other, answers_reply, conversation_closed, reply_cue


@dataclass
class _Channel:
    touched: float
    recent: deque[str] = field(default_factory=lambda: deque(maxlen=6))
    pending: OrderedDict[str, tuple[int | None, bool]] = field(default_factory=OrderedDict)
    sent_ids: deque[int] = field(default_factory=lambda: deque(maxlen=32))
    participants: OrderedDict[str, float] = field(default_factory=OrderedDict)
    last_reply_at: float = float("-inf")
    last_reply_author: int | None = None
    expected: str = ""
    last_unsolicited_at: float = float("-inf")


class DiscordTextPolicy:
    """Channel-isolated context, direct addressing and measured participation."""

    def __init__(self, *, bot_name="Jade", auto_rate=0.20, cooldown_seconds=180,
                 followup_seconds=90, max_channels=128, clock=time.monotonic, rng=None):
        if (not isinstance(bot_name, str) or not bot_name.strip()
                or not 0 <= auto_rate <= 1
                or not 30 <= cooldown_seconds <= 3600
                or not 0 <= followup_seconds <= 300
                or not 1 <= max_channels <= 256):
            raise ValueError("invalid Discord text participation settings")
        self.bot_name = bot_name.strip()
        self.auto_rate = auto_rate
        self.cooldown_seconds = cooldown_seconds
        self.followup_seconds = followup_seconds
        self.max_channels = max_channels
        self.clock = clock
        self.rng = rng or random.Random()
        self.channels: OrderedDict[str, _Channel] = OrderedDict()

    def _channel(self, channel: str, now: float) -> _Channel:
        # Context never survives a long idle period, restart or channel change.
        for key, state in list(self.channels.items()):
            if now - state.touched > 1800:
                del self.channels[key]
        if channel not in self.channels:
            if len(self.channels) >= self.max_channels:
                self.channels.popitem(last=False)
            self.channels[channel] = _Channel(now)
        state = self.channels[channel]
        state.touched = now
        self.channels.move_to_end(channel)
        return state

    def observe(self, message, incoming: Incoming, *, own_user_id=None) -> Incoming | None:
        """Return selected messages for the runtime; keep small passive context."""
        now = self.clock()
        state = self._channel(incoming.channel, now)
        text = incoming.text.strip()
        author = message.author
        author_id = getattr(author, "id", None)
        # Active contributors, not all guild members or silent spectators.
        # Solo means one verified non-bot speaker observed in this room recently.
        stale = [uid for uid, seen in state.participants.items() if now - seen >= 600]
        for uid in stale:
            state.participants.pop(uid, None)
        if (getattr(author, "bot", True) is False and type(author_id) is int
                and author_id > 0):
            uid = str(author_id)
            state.participants[uid] = now
            state.participants.move_to_end(uid)
            while len(state.participants) > 64:
                state.participants.popitem(last=False)
        solo = (getattr(author, "bot", True) is False
                and type(author_id) is int and str(author_id) in state.participants
                and len(state.participants) == 1)
        recent = tuple(state.recent)  # Excludes the current message.

        mentions = getattr(message, "mentions", ()) or ()
        ping = own_user_id is not None and (
            any(getattr(user, "id", None) == own_user_id for user in mentions)
            or bool(re.search(r"<@!?" + re.escape(str(own_user_id)) + r">", text)))
        ref = getattr(message, "reference", None)
        resolved = getattr(ref, "resolved", None)
        ref_author = getattr(getattr(resolved, "author", None), "id", None)
        reply_to_jade = (own_user_id is not None and ref_author == own_user_id
                         or getattr(ref, "message_id", None) in state.sent_ids)
        named = (not text.casefold().startswith("!jade-memoire")
                 and bool(re.search(r"(?<!\w)" + re.escape(self.bot_name) + r"(?!\w)",
                                    text, flags=re.IGNORECASE)))
        command = (text.casefold().startswith(("!response", "!rsp"))
                   or bool(re.fullmatch(
                       r"!jade-memoire(?:\s+(?:activer|etat|autobiographie|supprimer-self|confirmer|identite|delier)(?:\s+[A-Za-z0-9._-]{1,128})?)?\s*",
                       text, flags=re.IGNORECASE)))
        dm = getattr(message, "guild", None) is None
        direct = bool(ping or reply_to_jade or named or command or dm)
        other_person = addressed_to_other(
            message, own_user_id=own_user_id, bot_name=self.bot_name)
        expected, state.expected = state.expected, ""
        resolved_turn = not direct and not solo and conversation_closed(text)
        if (not direct and not other_person and not resolved_turn and not getattr(author, "bot", False)
                and author_id is not None and author_id == state.last_reply_author
                and now - state.last_reply_at < min(45, self.followup_seconds)
                and answers_reply(expected, text)):
            direct = True
        question = text.rstrip().endswith(("?", "？"))
        followup = (not resolved_turn and not getattr(author, "bot", False)
                    and author_id is not None
                    and state.last_reply_author == author_id
                    and now - state.last_reply_at < self.followup_seconds
                    and (question or text.casefold().startswith(
                        ("et ", "mais ", "donc ", "pourquoi ", "comment ", "sinon "))))
        unsolicited = (not direct and not followup and not resolved_turn and not getattr(author, "bot", False)
                       and not text.startswith(("!", "/", "."))
                       and len(text) <= 500
                       and now - state.last_unsolicited_at >= self.cooldown_seconds
                       and self.rng.random() < self.auto_rate)
        # An explicit mention/reply to another human is not Jade's turn.
        if other_person and not direct:
            unsolicited = False
            followup = False
            solo = False
        # Direct addressing includes an immediate answer to a delivered prompt.
        # Contextual follow-ups are still sampled; solo conversations are not.
        selected = direct or solo or (followup and self.rng.random() < self.auto_rate) or unsolicited
        # Do not bill for very long messages, even when someone pings Jade.
        if len(text) > 1200:
            selected = False

        # Keep the source short, bounded and labelled as untrusted channel text.
        # Confirmation tokens are one-use identity proofs, never context for
        # later LLM turns or another speaker in this Discord room.
        snippet = ("!jade-memoire confirmer [code masqué]"
                   if re.match(r"^!jade-memoire\s+confirmer(?:\s|$)", text, re.I)
                   else " ".join(text.split())[:240])
        state.recent.append(f"{incoming.author[:48]} : {snippet}")
        if not selected:
            return None
        if unsolicited:
            # Reserve the cooldown on selection, before a queued response arrives.
            state.last_unsolicited_at = now
        if incoming.message_id:
            state.pending[incoming.message_id] = (author_id, direct)
            if len(state.pending) > 32:
                state.pending.popitem(last=False)
        return replace(incoming, force_reply=True, direct_request=direct, context=recent)

    def note_sent(self, channel: str, *, source_message_id: str = "",
                  sent_message_id: int | None = None, sent_text: str = "") -> None:
        state = self.channels.get(channel)
        if state is None:
            return
        author_id, direct = state.pending.pop(source_message_id, (None, False))
        state.expected = reply_cue(sent_text) if direct else ""
        state.last_reply_at = self.clock()
        state.last_reply_author = author_id
        if isinstance(sent_message_id, int):
            state.sent_ids.append(sent_message_id)

    def note_part(self, channel: str, sent_message_id: int | None) -> None:
        state = self.channels.get(channel)
        if state is not None and type(sent_message_id) is int:
            state.sent_ids.append(sent_message_id)

    def forget_pending(self, channel: str, message_id: str) -> None:
        state = self.channels.get(channel)
        if state is not None:
            state.pending.pop(message_id, None)
