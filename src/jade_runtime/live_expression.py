"""Choose one facial performance for a mobile Live reply independently of audio playback."""
import asyncio
from dataclasses import dataclass
import logging

from .gestures import GESTURE_QUESTION, SIDE_QUESTION, Gesture, select_gesture
from .intent_engine import INTENTS
from .interaction_events import LIVE_TRANSCRIPT_ROLES
from .live_config import DECISION_QUESTION


LOG = logging.getLogger("jade.live.expression")
SPEECH_GAP_MS = 3000
_DECISION_WAIT_SECONDS = .7
_MAX_PENDING_DECISIONS = 32


@dataclass
class _Turn:
    number: int
    user_end: int | None
    user_id: str | None
    output_start: int | None = None
    output_end: int | None = None
    heard_output: bool = False
    scheduled: bool = False
    delegation_id: str | None = None
    resolved: bool = False
    intent: str | None = None
    latest_output_decision: str | None = None

    @property
    def id(self):
        return f"face-{self.number}"


class MobileLiveExpression:
    """The provider uses timestamped fragments, with no end-of-turn marker."""

    def __init__(self, choose, publish, valid, *, gather_seconds=.18, trace_outcome=None,
                 decisions=False):
        self.choose = choose
        self.publish = publish
        self.valid = valid
        self.gather_seconds = gather_seconds
        self.trace_outcome = trace_outcome
        self.decisions = decisions
        self.turn = None
        self.task = None
        self.context = []
        self._pending_decisions = {}

    def cancel(self):
        if self.task and not self.task.done():
            self.task.cancel()

    async def _publish_outcome(self, event, *, origin, **details):
        if self.trace_outcome is not None:
            self.trace_outcome(event, origin=origin, **details)
        await self.publish(event)

    async def _begin(self, *, continues_turn_id=None):
        number = self.turn.number + 1 if self.turn else 1
        self.cancel()
        self.turn = _Turn(number, None, None)
        pending = {"type": "intent_pending", "turn_id": self.turn.id}
        if continues_turn_id:
            pending["continues_turn_id"] = continues_turn_id
        await self.publish(pending)
        return self.turn

    async def delegated(self, segments, *, intent, input_events, delegation_id, gesture=None):
        """The dialogue model already chose the spoken result's intent."""
        if not segments or intent not in INTENTS or not self.valid():
            return
        user = next((s for s in reversed(segments) if s["role"] == "user"), None)
        if not user or not set(input_events).intersection(user["event_ids"]):
            return
        turn = self.turn
        if turn and turn.delegation_id == delegation_id:
            return
        # A spoken acknowledgement before the result is its own performance.
        continues = turn.id if turn and turn.heard_output and turn.user_id == user["segment_id"] else None
        reuse = turn is not None and not turn.heard_output and turn.intent == intent
        if not reuse and (turn is None or turn.scheduled or turn.resolved):
            turn = await self._begin(continues_turn_id=continues)
        turn.user_id, turn.user_end = user["segment_id"], user["end_ms"]
        turn.delegation_id, turn.scheduled, turn.resolved = delegation_id, True, True
        turn.intent = intent
        # Until the provider transcribes NEW speech, ignore snapshots that
        # still end on the acknowledgement. Its echo may arrive after a pause.
        turn.output_start = turn.output_end = segments[-1]["end_ms"]
        if reuse:
            return
        decision = {"type": "live_intent", "turn_id": turn.id, "intent": intent}
        if isinstance(gesture, Gesture):
            decision.update(gesture.payload())
        if continues:
            decision["continues_turn_id"] = continues
        await self._publish_outcome(decision, origin="delegated_reply", delegation_id=delegation_id)

    async def decision(self, event, segments):
        """Only accept answers from a trusted trigger on a known transcript fragment."""
        if not self.decisions or not self.valid() or event.get("delegation_id") is not None:
            return
        kind = event.get("source_event_type")
        role = LIVE_TRANSCRIPT_ROLES.get(kind) if isinstance(kind, str) else None
        source_id = event.get("source_event_id")
        trigger = event.get("trigger_id")
        completed = event.get("event")
        if (role is None or not isinstance(source_id, str) or not 1 <= len(source_id) <= 256
                or not isinstance(trigger, str) or not 1 <= len(trigger) <= 256
                or not isinstance(completed, dict) or completed.get("type") != "decision.completed"):
            return
        decision = completed.get("decision")
        answers = decision.get("answers") if isinstance(decision, dict) else None
        if not isinstance(answers, list) or not 1 <= len(answers) <= 3:
            return

        def choice(name, missing=None):
            found = [a for a in answers if isinstance(a, dict) and a.get("name") == name]
            if not found:
                return missing
            if len(found) == 1 and found[0].get("type") == "choice":
                return found[0].get("choice")
            return None

        intent = choice(DECISION_QUESTION)
        if not isinstance(intent, str) or (intent != "pending" and intent not in INTENTS):
            return
        gesture = select_gesture(choice(GESTURE_QUESTION), choice(SIDE_QUESTION, "auto"))
        self._pending_decisions[source_id] = (role, intent, gesture)
        if len(self._pending_decisions) > _MAX_PENDING_DECISIONS:
            self._pending_decisions.pop(next(iter(self._pending_decisions)))
        await self._apply_decisions(segments)

    async def _apply_decisions(self, segments):
        turn = self.turn
        if not self._pending_decisions or not segments or turn is None:
            return
        last = segments[-1]
        user = next((s for s in reversed(segments) if s["role"] == "user"), None)
        # Prefer an answer based on Jade's own words when both results are ready.
        candidate = None
        for segment in segments:
            for position, source_id in enumerate(segment["event_ids"]):
                result = self._pending_decisions.pop(source_id, None)
                if result is None:
                    continue
                role, intent, gesture = result
                if role != segment["role"]:
                    continue
                if role == "assistant" and segment is last and turn.heard_output:
                    ids = segment["event_ids"]
                    previous = turn.latest_output_decision
                    if previous in ids and position < ids.index(previous):
                        continue
                    turn.latest_output_decision = source_id
                    candidate = (intent, gesture, segment, "live_decisions_output")
                elif (role == "user" and segment is user and source_id == user["event_ids"][-1]
                      and user["segment_id"] == turn.user_id and not turn.heard_output):
                    candidate = (intent, gesture, segment, "live_decisions_input")
        if candidate is None or turn.resolved or turn.delegation_id or not self.valid():
            return
        intent, gesture, segment, origin = candidate
        if intent == "pending":
            return
        turn.resolved, turn.intent = True, intent
        self.cancel()
        event = {"type": "live_intent", "turn_id": turn.id, "intent": intent}
        if gesture:
            event.update(gesture.payload())
        await self._publish_outcome(event, origin=origin, end_ms=segment["end_ms"])

    async def observe(self, segments):
        if not segments or not self.valid():
            return
        user = next((s for s in reversed(segments) if s["role"] == "user"), None)
        last = segments[-1]
        turn = self.turn
        # A late user fragment may acquire an earlier ID or arrive interleaved
        # with a brief acknowledgement. Keep overlapping parts of that utterance.
        new_user = (user and turn and turn.user_id != user["segment_id"]
                    and turn.output_start is not None
                    and user["start_ms"] >= turn.output_start
                    and (turn.user_end is None or user["start_ms"] >= turn.user_end)
                    and (user["start_ms"] >= turn.output_end
                         or turn.user_end is None or user["start_ms"] - turn.user_end > 700))
        new_input_without_reply = (
            last["role"] == "user" and turn and turn.resolved and turn.output_start is None
            and turn.user_id != last["segment_id"] and turn.user_end is not None
            and last["start_ms"] - turn.user_end >= SPEECH_GAP_MS
        )
        new_speech = (turn and turn.heard_output and last["role"] == "assistant"
                      and last["start_ms"] - turn.output_end >= SPEECH_GAP_MS)
        if turn is None or new_user or new_input_without_reply or new_speech:
            turn = await self._begin()
        if user:
            turn.user_id = user["segment_id"]
            turn.user_end = user["end_ms"]
        # Classify the actual words Jade is about to say. Include the previous
        # exchange for continuations such as "again". No private history lookup.
        if last["role"] != "assistant":
            await self._apply_decisions(segments)
            return
        if turn.delegation_id and not turn.heard_output and last["end_ms"] <= turn.output_end:
            return
        self.context = [{"role": s["role"], "text": s["text"][:600]} for s in segments[-5:]]
        if turn.output_start is None:
            turn.output_start = last["start_ms"]
        turn.output_end = max(turn.output_end or turn.output_start, last["end_ms"])
        turn.heard_output = True
        await self._apply_decisions(segments)
        if not turn.scheduled and not turn.resolved:
            turn.scheduled = True
            if self.choose is not None:
                self.task = asyncio.create_task(self._decide(turn), name="jade-mobile-expression")

    async def _decide(self, turn):
        try:
            await asyncio.sleep(_DECISION_WAIT_SECONDS if self.decisions else self.gather_seconds)
            if self.turn is not turn or turn.resolved or not self.valid():
                return
            result = await asyncio.wait_for(self.choose(list(self.context)), 4.5)
            intent, variant = result["intent"], result["variant"]
            if intent not in INTENTS or variant not in (None, "A", "B"):
                raise ValueError("invalid performance")
            event = {"type": "live_intent", "turn_id": turn.id, "intent": intent}
            gesture = select_gesture(result.get("gesture"), result.get("side", "auto"))
            if gesture:
                event.update(gesture.payload())
            if variant:
                event["variant"] = variant
        except asyncio.CancelledError:
            raise
        except Exception as error:
            LOG.warning("Expression mobile indisponible tour=%d cause=%s", turn.number, type(error).__name__)
            event = {"type": "intent_unavailable", "turn_id": turn.id}
        if self.turn is turn and not turn.resolved and self.valid():
            # A failed fallback can still be rescued by a native result for this turn.
            turn.resolved = "intent" in event or not self.decisions
            turn.intent = event.get("intent")
            await self._publish_outcome(event, origin="mobile_llm")
            if "intent" in event:
                LOG.info("Expression mobile LLM tour=%d intention=%s variante=%s",
                         turn.number, intent, variant or "auto")
