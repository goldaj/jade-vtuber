"""Bounded per-conversation orchestration, generation and delivery lifecycles."""
import asyncio
import logging
from dataclasses import dataclass, field, replace
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
import time
from .dialogue import Dialogue
from .disclosure import redact_text
from .provider_contracts import describe_chat
from .incidents import explain_incident
from .messages import Incoming, Reply
from .interaction_events import InteractionEvent, ReplyEvent, OperationResultEvent, PrivateImagePayload, classic_lane, validate_reply_origin
from .output_router import OutputPlan
from .stream_sessions import StreamSessions, StreamBinding, StreamUnavailable
from .turn_logging import record_input, record_reply, record_outcome, record_delivery
from .session_logging import bind_turn, reset_turn, event
from .turn_arbitration import ArbitratingQueue, TurnArbiter, choose_ready
from .turn_metrics import TurnMetrics, bind_metrics, reset_metrics
from .mission_config import is_mission_command


_CURRENT_WORK = ContextVar("jade_runtime_current_work", default=None)
_SHARED_VOICE = frozenset({"microphone", "discord_voice", "console", "twitch"})


class BusyTurn(asyncio.QueueFull):
    """An ignored classic turn; never queue, log or infer its content."""


@dataclass
class Work:
    message: Incoming = field(repr=False)
    deadline: float | None = None
    result: asyncio.Future | None = None
    cancelled: bool = False
    task: asyncio.Task | None = None
    turn: int = 0
    queued_at: float = field(default_factory=time.monotonic)
    finished: asyncio.Future | None = field(default=None, repr=False)
    delivery_started: bool = False
    phase: str = "queued"
    timer: asyncio.TimerHandle | None = field(default=None, repr=False)
    # Trusted in-process operation, never supplied by a transport payload.
    # Live delegations use the conversation lane without a second chat/TTS reply.
    operation: Callable | None = field(default=None, repr=False)
    media: PrivateImagePayload | None = field(default=None, repr=False)
    interaction: InteractionEvent = field(init=False, repr=False)
    output_plan: OutputPlan | None = field(default=None, init=False, repr=False)
    stream_binding: StreamBinding | None = field(default=None, repr=False)
    stream_valid: Callable[[], bool] | None = field(default=None, repr=False)

    def __post_init__(self):
        self.interaction = InteractionEvent(
            self.turn, self.message, "operation" if self.operation is not None else "message", self.media)

    @property
    def voice_lane(self):
        return self.operation is None and self.message.platform in _SHARED_VOICE

    def valid(self):
        return (not self.cancelled and self.phase != "finished"
                and (self.deadline is None or asyncio.get_running_loop().time() < self.deadline)
                and (self.stream_valid is None or self.stream_valid()))


@dataclass
class PreparedTurn:
    """Shared policy/context preparation for classic turns and Live delegations."""
    command_reply: Reply | None = None
    memory_context: str = ""
    history_messages: list | None = None
    history_loader: Callable | None = field(default=None, repr=False)
    memory_action: object = None
    web_action: object = None
    document_action: object = None
    reminder_action: object = None
    runtime_action: object = None
    runtime_note: str = ""

    def dialogue_arguments(self):
        return {name: getattr(self, name) for name in (
            "memory_context", "history_messages", "history_loader", "memory_action", "web_action",
            "document_action", "reminder_action", "runtime_action", "runtime_note")}


class Runtime:
    def __init__(self, dialogue: Dialogue, on_reply: Callable[[Reply], Awaitable[None]],
                 max_queue: int = 64, on_stream_start=None, delivery_plan=None,
                 memory_service=None, cross_channel=None, web_service=None,
                 on_incident=None, document_service=None, reminder_service=None,
                 *, max_generating=1, max_active_turns=8, drop_classic_busy=False):
        if not 1 <= max_queue <= 1024:
            raise ValueError("invalid queue limit")
        if (type(max_generating) is not int or type(max_active_turns) is not int
                or not 1 <= max_generating <= 4 or not max_generating <= max_active_turns <= 16):
            raise ValueError("invalid runtime concurrency limits")
        if type(drop_classic_busy) is not bool:
            raise ValueError("invalid busy policy")
        self.drop_classic_busy = drop_classic_busy
        self.stream_sessions = StreamSessions()
        self._classic_reservations = {}
        # Immutable published snapshot: the Discord receive thread reads only
        # this reference, never an event-loop-owned mutable dictionary.
        self._classic_snapshot = frozenset()
        self.ignored_classic = 0
        self.max_generating = max_generating
        self.max_active_turns = max_active_turns
        # Reserve at least one active slot for a non-voice turn when possible.
        self.max_voice_turns = max(1, min(2, max_active_turns - 1))
        self.dialogue, self.on_reply = dialogue, on_reply
        self.on_stream_start = on_stream_start
        self.delivery_plan = delivery_plan
        self.memory_service = memory_service
        self.cross_channel = cross_channel
        self.web_service = web_service
        self.document_service = document_service
        self.reminder_service = reminder_service
        self.runtime_actions = None
        self.missions = None
        self.on_incident = on_incident
        self.queue = ArbitratingQueue(maxsize=max_queue)
        self.arbiter = TurnArbiter(dialogue.backend) if isinstance(dialogue, Dialogue) else None
        self.worker = None
        self._active: dict[int, Work] = {}
        self._active_keys = set()
        self._generating = 0
        self._wake = asyncio.Event()
        # PC/Discord classic audio still shares subtitle/audio gate resources.
        # Serialize that physical lane until the separate output-router project.
        self._voice_delivery = asyncio.Lock()
        self.state = "STOPPED"
        self._abort = False
        self.log = logging.getLogger("jade.runtime")
        self.latency_log = logging.getLogger("jade.latency")
        self._turn_sequence = 0
        self.errors = 0
        self._stop_lock = asyncio.Lock()
        self.metrics = TurnMetrics()

    async def start(self):
        if self.state != "STOPPED" or (self.worker and not self.worker.done()):
            raise RuntimeError("runtime already running")
        self.state = "RUNNING"
        self._abort = False
        self._wake.clear()
        self.worker = asyncio.create_task(self._process(), name="jade-consumer")

    async def submit(self, message: Incoming, *, deadline=None, result=None,
                     operation=None, media=None):
        if media is not None and (operation is None or not isinstance(media, PrivateImagePayload)
                                  or message.platform != "mobile"):
            raise ValueError("private media operation required")
        if self.state != "RUNNING" or self.worker is None or self.worker.done():
            raise RuntimeError("runtime is not running")
        if message.stream_session_id:
            raise ValueError("stream identity must be assigned by Runtime")
        binding = None
        if operation is None:
            if self.classic_busy(message.platform, message.channel):
                self.ignored_classic += 1
                raise BusyTurn("classic conversation busy")
            try:
                binding = self.stream_sessions.admit(message)
            except StreamUnavailable as exc:
                self.ignored_classic += 1
                raise BusyTurn("stream unavailable") from exc
            if binding is not None:
                message = replace(message, stream_session_id=binding.identifier)
        elif self.stream_sessions.match(message.platform, message.channel) is not None:
            # Until native Stream Live is integrated, no parallel native
            # delegation may claim the explicitly classical Stream lane.
            raise BusyTurn("classic stream owns conversation")
        self._turn_sequence += 1
        item = Work(message, deadline, result, turn=self._turn_sequence,
                    finished=asyncio.get_running_loop().create_future(),
                    operation=operation, media=media, stream_binding=binding,
                    stream_valid=(lambda: self.stream_sessions.valid(binding)) if binding else None)
        self.queue.put_nowait(item)
        home = getattr(self.runtime_actions, "home", None)
        if home is not None and not message.system_initiative and operation is None:
            home.interact()
        if (self.drop_classic_busy or binding is not None) and operation is None:
            self._classic_reservations[item.interaction.admission_lane] = item
            self._classic_snapshot = frozenset(self._classic_reservations)
        self.metrics.begin(item.turn, item.interaction.origin_key[0],
                           item.interaction.modality, item.queued_at)
        if message.preprocess_ms is not None:
            self.metrics.duration(item.turn, "stt_duration", message.preprocess_ms)
        if deadline is not None:
            item.timer = asyncio.get_running_loop().call_at(deadline, self._expire_work, item)
        self._wake.set()
        if self.missions is not None:
            self.missions.notify()
        return item

    async def submit_operation(self, message, operation, *, deadline=None, result=None, media=None):
        """Admit a backend operation with the same bounded conversation admission.

        Its result is private to its caller. No on_reply, local TTS, avatar,
        chat delivery or automatic conversation persistence is run here.
        """
        if not callable(operation):
            raise ValueError("operation must be callable")
        return await self.submit(message, deadline=deadline, result=result,
                                 operation=operation, media=media)

    async def prepare_turn(self, incoming, *, turn_id=0, commands=True,
                           on_timing=None, valid=lambda: True, skip_recall=False):
        """Resolve the current verified identity, policies and capabilities once.

        Native Live session seeding uses commands=False: an opening event is
        not a human request and must never write a memory or invoke an action.
        """
        prepared = PreparedTurn()
        current = self._current_item()
        # A mission command must be real authenticated human input, not a
        # model-generated Live delegation or session seed.
        if (commands and self.missions is not None and current is not None
                and current.operation is None):
            result = self.missions.command(incoming, valid=valid)
            if result is not None:
                prepared.command_reply = Reply(incoming, result)
        elif (commands and current is not None and current.operation is None
                and self.missions is None and not incoming.system_initiative
                and is_mission_command(incoming.text)):
            # Refuse the feature locally rather than sending an executable-looking
            # command to the LLM. No engine/schema/worker or planner is created.
            prepared.command_reply = Reply(incoming, "Missions et routines indisponibles pour le moment : activation prévue avec une IA locale.")
        if self.runtime_actions is not None:
            prepared.runtime_note = await self.runtime_actions.turn_note(incoming)
            if commands and prepared.command_reply is None:
                result = self.runtime_actions.command(incoming, valid=valid)
                if result is not None:
                    prepared.command_reply = Reply(incoming, result)
                else:
                    prepared.runtime_action = self.runtime_actions.for_turn(incoming, valid=valid)
        if commands and prepared.command_reply is None and self.cross_channel is not None:
            prepared.command_reply = await self.cross_channel.command(incoming)
        if self.memory_service is not None:
            event("turn_stage", stage="memory_start")
            if on_timing:
                on_timing("memory_start")
            auto_enroll = getattr(self.memory_service, "ensure_auto_enrolled", None)
            if callable(auto_enroll):
                await auto_enroll(incoming)
            if commands and prepared.command_reply is None:
                identity = getattr(self.dialogue, "identity", None)
                # Prefer actual natural-language interpretation by Jade when
                # its writing tool is connected. Keep explicit technical
                # commands and the deterministic fallback for tool-free models.
                interpret_feedback = (prepared.runtime_action is not None
                                      and describe_chat(self.dialogue.backend).tools
                                      and not incoming.text.strip().casefold().startswith("!jade-correction"))
                if identity is not None and not interpret_feedback:
                    # Feedback checks current turn/session validity in the
                    # transaction. Work.valid() requires the owning loop.
                    feedback = identity.feedback(incoming, valid=valid)
                    if feedback is not None and feedback[0] is not None:
                        result, version = feedback
                        prepared.command_reply = Reply(incoming, result.text, identity_revision=version)
                if prepared.command_reply is None:
                    prepared.command_reply = await self.memory_service.command(incoming)
            if prepared.command_reply is None:
                if not skip_recall:
                    prepared.memory_context = await self.memory_service.context_for(incoming)
                prepare = getattr(self.memory_service, "prepare_memory_action", None)
                if callable(prepare):
                    prepared.memory_action = await prepare(incoming)
                if isinstance(self.dialogue, Dialogue) and not incoming.stream_session_id:
                    async def load_history():
                        return await self.memory_service.history_for(incoming)
                    prepared.history_loader = load_history
            event("turn_stage", stage="memory_end",
                  memory_tool_available=prepared.memory_action is not None)
            if on_timing:
                on_timing("memory_end")
        if (prepared.command_reply is None and self.cross_channel is not None
                and not incoming.stream_session_id):
            resumed = await self.cross_channel.context_for(incoming)
            if resumed:
                extend = getattr(prepared.memory_context, "with_annex", None)
                prepared.memory_context = (extend(resumed) if callable(extend)
                                           else (prepared.memory_context + "\n" + resumed).strip())
        if prepared.command_reply is None and self.web_service is not None:
            prepared.web_action = self.web_service.for_turn(incoming, turn_id)
        if prepared.command_reply is None and self.document_service is not None:
            prepared.document_action = await self.document_service.for_turn(incoming)
        if prepared.command_reply is None and self.reminder_service is not None:
            prepared.reminder_action = await self.reminder_service.for_turn(incoming)
        return prepared

    async def _execute_operation(self, item):
        context_token = bind_turn(item.turn, item.message)
        metrics_token = bind_metrics(self.metrics, item.turn)
        self.mark_timing("queue_start")
        try:
            if not item.valid():
                raise TimeoutError("message expired")
            result = OperationResultEvent(item.interaction, await item.operation(item))
            if not item.valid():
                raise TimeoutError("message expired")
            if item.result is not None and not item.result.done():
                item.result.set_result(result.payload)
            self.mark_timing("turn_complete")
            event("external_operation_complete")
        except BaseException as exc:
            self.mark_timing("turn_cancelled" if isinstance(
                exc, asyncio.CancelledError) else "turn_failed")
            raise
        finally:
            reset_metrics(metrics_token)
            reset_turn(context_token)

    def classic_busy(self, platform, channel):
        """Thread-safe snapshot read; never call a voice transport under its lock."""
        binding = self.stream_sessions.match(platform, channel)
        if binding is not None:
            return binding.lane in self._classic_snapshot
        return self.drop_classic_busy and classic_lane(platform, channel) in self._classic_snapshot

    def stream_input_allowed(self, source):
        # Transport-side prefilter before social inference or passive history.
        try:
            self.stream_sessions.admit(source)
            return True
        except StreamUnavailable:
            return False

    def activate_stream(self, **association):
        """Trusted composition only; never called from a message or model tool."""
        if self.state != "RUNNING":
            raise StreamUnavailable("runtime not running")
        twitch = association["twitch_channel"].casefold()
        discord = association["discord_channel"]
        def affected(item):
            source = item.message
            return ((source.platform == "twitch" and source.channel.casefold() == twitch)
                    or (source.platform in ("discord", "discord_voice") and source.channel == discord))
        if any(affected(item) for item in (*self._active.values(), *self.queue.pending())):
            raise StreamUnavailable("previous conversation still active")
        return self.stream_sessions.activate(**association)

    async def disable_stream(self):
        binding = self.stream_sessions.disable()
        if binding is None:
            return
        affected = [item for item in (*self._active.values(), *self.queue.pending())
                    if item.stream_binding is binding]
        for item in affected:
            self.cancel_work(item)
        if affected:
            await asyncio.gather(*(item.finished for item in affected), return_exceptions=True)

    def current_stream_binding(self):
        item = self._current_item()
        return item.stream_binding if item is not None and self.current_valid() else None

    def _release_classic(self, item):
        key = item.interaction.admission_lane
        if self._classic_reservations.get(key) is item:
            del self._classic_reservations[key]
            self._classic_snapshot = frozenset(self._classic_reservations)

    def _finish_pending(self, item, outcome):
        if item.timer is not None:
            item.timer.cancel()
            item.timer = None
        item.phase = "finished"
        self._release_classic(item)
        self.metrics.end(item.turn, outcome)
        if item.finished is not None and not item.finished.done():
            item.finished.set_result(None)
        self._wake.set()
        if self.missions is not None:
            self.missions.notify()

    def cancel_work(self, item):
        self._cancel(item, expired=False)

    def _expire_work(self, item):
        self._cancel(item, expired=True)

    def _cancel(self, item, *, expired):
        if item.cancelled or item.phase == "finished":
            return
        if item.task is not None and item.task.done():
            return  # Completion callback owns this already completed task.
        item.cancelled = True
        if item.result is not None and not item.result.done():
            if expired:
                item.result.set_exception(TimeoutError("message expired"))
            else:
                item.result.cancel()
        if item.task is not None:
            item.task.cancel()
        elif self.queue.discard(item):
            self._finish_pending(item, "expired" if expired else "cancelled")

    def begin_shutdown(self):
        if self.state == "STOPPED" or self._abort:
            return
        self.state = "STOPPING"
        self._abort = True
        if self.missions is not None:
            self.missions.begin_shutdown()
        for item in tuple(self._active.values()):
            self.cancel_work(item)
        self._discard_pending()
        self._wake.set()

    def _discard_pending(self):
        # Remove via the normal cancellation path so capacity, metrics,
        # timer and finished are released exactly once.
        for item in self.queue.pending():
            self.cancel_work(item)

    async def idle(self):
        await self.queue.join()

    @property
    def active(self):
        """Compatibility diagnostic, never an authorization fallback."""
        item = self._current_item()
        if item is not None:
            return item
        return next(iter(self._active.values())) if len(self._active) == 1 else None

    def _current_item(self):
        current = _CURRENT_WORK.get()
        if current is None or current[0] is not self:
            return None
        item = current[1]
        return item if self._active.get(item.turn) is item else None

    def current_valid(self):
        # Child audio/hotkey callbacks inherit this exact turn. No callback
        # can borrow authority from another concurrently active conversation.
        item = self._current_item()
        return not self._abort and item is not None and item.valid()

    def current_output_plan(self):
        item = self._current_item()
        return item.output_plan if item is not None and self.current_valid() else None

    def concurrency_status(self):
        """Aggregate operational counts only, no text, IDs or channel names."""
        return {"queued": self.queue.qsize(), "active": len(self._active),
                "ignored_classic": self.ignored_classic,
                "generating": self._generating,
                "delivery_or_commit": len(self._active) - self._generating,
                "generation_limit": self.max_generating,
                "active_limit": self.max_active_turns,
                "shared_voice_limit": self.max_voice_turns}

    def supervision_status(self):
        """Private, on-demand snapshot of known local measurements only.

        No raw log reading, identities, pending turn identifiers, prices or
        external health checks. Unknown adapter categories are not disclosed.
        """
        platforms = {"console", "microphone", "local_http", "mobile",
                     "discord", "discord_voice", "twitch"}
        stages = {"total_ms", "llm_duration_ms", "memory_duration_ms",
                  "delivery_duration_ms", "stt_duration"}
        groups = []
        for row in self.metrics.summary():
            if row["platform"] not in platforms or row["modality"] not in {"text", "voice", "image"}:
                continue
            groups.append({
                "platform": row["platform"], "modality": row["modality"],
                "samples": row["samples"], "failed_or_cancelled": row["failed"],
                "latency": {name: point for name, point in row["latency"].items() if name in stages},
                "usage": row["usage"],
            })
        return {"source": "local_classic_runtime", "concurrency": self.concurrency_status(),
                "window_samples_per_group": self.metrics.max_samples,
                "groups": groups, "first_audible_ms": None, "cost_usd": None,
                "limits": "process-local rolling samples; native Live and human reception not measured"}

    def mark_timing(self, stage):
        """Optional local timing: no message content or participant identity."""
        item = self._current_item()
        if item is not None:
            self.metrics.mark(item.turn, stage)
        if item is not None and self.latency_log.isEnabledFor(logging.INFO):
            self.latency_log.info(
                "turn=%d platform=%s modality=%s stage=%s since_queue_ms=%.1f",
                item.turn, item.message.platform,
                item.interaction.modality,
                stage, (time.monotonic() - item.queued_at) * 1000)

    def _release_generation(self, item):
        if item.phase == "generating":
            item.phase = "delivery"
            self._generating -= 1
            self._wake.set()
            if self.missions is not None:
                self.missions.notify()

    async def stop(self, *, graceful=True, timeout=5.0):
        async with self._stop_lock:
            if self.worker is None:
                self.state = "STOPPED"
                return
            self.state = "STOPPING"
            end = asyncio.get_running_loop().time() + timeout
            if not graceful:
                self.begin_shutdown()
            if graceful and not self._abort:
                try:
                    await asyncio.wait_for(self.queue.join(), timeout=max(0, end - asyncio.get_running_loop().time()))
                except TimeoutError:
                    self.begin_shutdown()
            # Do not cancel the dispatcher before all owned tasks have run
            # their cleanup. A timed-out shutdown remains STOPPING for retry.
            if self._active or not self.queue.empty():
                try:
                    await asyncio.wait_for(self.queue.join(), timeout=max(0, end - asyncio.get_running_loop().time()))
                except TimeoutError:
                    raise TimeoutError("active work did not stop") from None
            worker = self.worker
            if not worker.done():
                worker.cancel()
            done, _ = await asyncio.wait({worker}, timeout=max(0, end - asyncio.get_running_loop().time()))
            if not done:
                raise TimeoutError("runtime dispatcher did not stop")
            if not worker.cancelled():
                worker.result()
            home = getattr(self.runtime_actions, "home", None)
            remaining = end - asyncio.get_running_loop().time()
            if graceful and home is not None and remaining > 0:
                try:
                    await asyncio.wait_for(home.flush(final=True), min(remaining, 0.5))
                except TimeoutError:
                    self.log.warning("Dernière mise à jour des occupations encore en cours")
            self.worker = None
            self.state = "STOPPED"

    async def _execute(self, item):
        if not item.valid():
            raise TimeoutError("message expired")
        if item.operation is not None:
            return await self._execute_operation(item)
        context_token = bind_turn(item.turn, item.message)
        metrics_token = bind_metrics(self.metrics, item.turn)
        self.mark_timing("queue_start")
        record_input(item.turn, item.message)
        turn = None
        committed = False
        command_reply = None
        memory_context = ""
        history_messages = None
        memory_action = None
        web_action = None
        document_action = None
        reminder_action = None
        destinations = ()
        owns_voice = False
        deferred_buffered = False
        try:
            prepared = await self.prepare_turn(
                item.message, turn_id=item.turn, on_timing=self.mark_timing, valid=item.valid)
            command_reply = prepared.command_reply
            memory_context = prepared.memory_context
            history_messages = prepared.history_messages
            memory_action = prepared.memory_action
            web_action = prepared.web_action
            document_action = prepared.document_action
            reminder_action = prepared.reminder_action
            if (command_reply is None and self.on_stream_start is not None
                    and item.message.platform == "discord_voice"
                    and item.stream_binding is None
                    and describe_chat(self.dialogue.backend).streaming
                    # Never drop tools just to obtain progressive audio.
                    and (describe_chat(self.dialogue.backend).streaming_tools
                         or not describe_chat(self.dialogue.backend).tools
                         or not any((memory_action, web_action, document_action,
                                     reminder_action, prepared.runtime_action)))
                    and not self._voice_delivery.locked()):
                # One progressive turn owns the physical voice lane. When it
                # is busy use the ordinary (single-generation) buffered path,
                # rather than block both generation slots on phrase queues.
                await self._voice_delivery.acquire()
                owns_voice = True
                if not item.valid():
                    raise TimeoutError("message expired")
                turn = self.on_stream_start(item.message)
                if turn is None:
                    self._voice_delivery.release()
                    owns_voice = False
            if command_reply is not None:
                reply = replace(command_reply, text=redact_text(command_reply.text))
            elif turn is None:
                if isinstance(self.dialogue, Dialogue):
                    # Discord buffered voice has the same delivery boundary
                    # as early/Stream voice: generated text is not spoken text.
                    deferred_buffered = (item.message.platform == "discord_voice"
                                         or (item.stream_binding is not None and item.message.platform == "twitch"))
                    reply = await self.dialogue.respond(item.message, valid=item.valid,
                                                        defer_history=deferred_buffered,
                                                        on_timing=self.mark_timing,
                                                        memory_context=memory_context,
                                                        history_messages=history_messages,
                                                        history_loader=prepared.history_loader,
                                                        memory_action=memory_action,
                                                        web_action=web_action,
                                                        document_action=document_action,
                                                        reminder_action=reminder_action,
                                                        runtime_action=prepared.runtime_action,
                                                        runtime_note=prepared.runtime_note)
                else:
                    reply = await self.dialogue.respond(item.message, valid=item.valid)
            else:
                reply = await self.dialogue.respond(
                    item.message, valid=item.valid, on_sentence=turn.emit,
                    on_timing=self.mark_timing, defer_history=True,
                    on_intent=getattr(turn, "set_intent", None),
                    memory_context=memory_context,
                    history_messages=history_messages, memory_action=memory_action,
                    history_loader=prepared.history_loader,
                    web_action=web_action, document_action=document_action,
                                                        reminder_action=reminder_action,
                                                        runtime_action=prepared.runtime_action,
                                                        runtime_note=prepared.runtime_note)
            if not item.valid():
                raise TimeoutError("message expired")
            # Generation is over; delivery and history confirmation retain
            # only this conversation lane and any shared physical voice lane.
            self._release_generation(item)
            if reply is None and turn is not None:
                await turn.abort()
                turn = None
            if turn is not None:
                await turn.finish_input()
            if reply is None:
                self.mark_timing("no_reply")
                record_outcome(item.turn, "no_reply")
            else:
                validate_reply_origin(item.interaction, reply)
                decision = self.delivery_plan(reply) if self.delivery_plan is not None else ("console_text",)
                if isinstance(decision, OutputPlan):
                    if decision.source != item.message or decision.source.observed_at != item.message.observed_at:
                        raise ValueError("output plan origin mismatch")
                    item.output_plan = decision
                    targets = decision.destinations
                else:
                    targets = tuple(decision)
                planned = ReplyEvent(item.interaction, reply, targets)
                destinations = planned.destinations
                reply = planned.payload
                record_reply(planned.sequence, reply, destinations)
            if item.result is not None and not item.result.done():
                if reply is None:
                    item.result.set_exception(RuntimeError("message not accepted"))
                else:
                    item.result.set_result(reply.text)
            if reply is not None:
                if not item.valid():
                    raise TimeoutError("message expired")
                if item.voice_lane and not owns_voice:
                    await self._voice_delivery.acquire()
                    owns_voice = True
                if not item.valid():
                    raise TimeoutError("message expired")
                self.mark_timing("delivery_start")
                try:
                    item.delivery_started = True
                    await self.on_reply(replace(reply, spoken=True if turn is not None else reply.spoken,
                                                diagnostic_sequence=item.turn))
                    record_delivery(item.turn, "handoff_completed", destinations=destinations)
                except Exception:
                    record_delivery(item.turn, "failed", destinations=destinations)
                    raise
                finally:
                    self.mark_timing("delivery_end")
            played = True
            if turn is not None:
                played = await turn.wait()
                await self.dialogue.commit_stream_response(item.message,
                                                           reply.text if played else None)
                committed = True
            if (turn is None and reply is not None and command_reply is None
                    and deferred_buffered and item.valid()):
                await self.dialogue.commit_stream_response(item.message, reply.text)
                committed = True
            if owns_voice:
                self._voice_delivery.release()
                owns_voice = False
            delivered = reply is not None and played and command_reply is None and item.valid()
            if delivered and isinstance(self.dialogue, Dialogue):
                self.dialogue.mood.expressed(item.message.history_key, reply.intent, source=item.message)
            if delivered and self.memory_service is not None:
                await self.memory_service.remember_turn(item.message, reply)
                if not getattr(memory_action, "used", False):
                    self.memory_service.schedule(item.message, reply)
            event("turn_complete", delivered=reply is not None and played)
            self.mark_timing("turn_complete")
        except BaseException as exc:
            self.mark_timing("turn_cancelled" if isinstance(
                exc, asyncio.CancelledError) else "turn_failed")
            record_outcome(item.turn, "cancelled" if isinstance(
                exc, asyncio.CancelledError) else "failed")
            if turn is not None:
                await turn.abort()
                if not committed and turn.has_submitted:
                    await self.dialogue.commit_stream_response(item.message, None)
            elif (deferred_buffered and not committed and item.delivery_started
                  and item.stream_binding is None and item.valid()):
                # Retain only the interruption marker for an attempted
                # ordinary voice delivery, not the unconfirmed response.
                await self.dialogue.commit_stream_response(item.message, None)
            raise
        finally:
            if owns_voice:
                self._voice_delivery.release()
            reset_metrics(metrics_token)
            reset_turn(context_token)

    def _finish_active(self, item, task):
        """Task callback also covers cancellation before its coroutine starts."""
        self._release_generation(item)
        if self._active.pop(item.turn, None) is not item:
            raise RuntimeError("runtime work accounting mismatch")
        self._active_keys.discard(item.interaction.conversation_key)
        if item.timer is not None:
            item.timer.cancel()
            item.timer = None
        if not task.cancelled():
            error = task.exception()
            if error is not None:
                # The normal task wrapper handles ordinary failures. Retain
                # fail-closed accounting if an unexpected exception escapes.
                self.errors += 1
                self.log.error("Runtime task failed outside wrapper: turn=%s type=%s",
                               item.turn, type(error).__name__)
                if item.result is not None and not item.result.done():
                    item.result.set_exception(RuntimeError("message processing failed"))
        elif item.result is not None and not item.result.done():
            item.result.cancel()
        item.phase = "finished"
        self._release_classic(item)
        self.metrics.end(item.turn, "cancelled" if item.cancelled or task.cancelled() else "complete")
        self.queue.task_done()
        if item.finished is not None and not item.finished.done():
            item.finished.set_result(None)
        self._wake.set()
        if self.missions is not None:
            self.missions.notify()

    async def _run_work(self, item):
        token = _CURRENT_WORK.set((self, item))
        try:
            if not item.valid():
                raise TimeoutError("message expired")
            await self._execute(item)
        except asyncio.CancelledError:
            if item.result is not None and not item.result.done():
                item.result.cancel()
            raise
        except Exception as exc:
            self.errors += 1
            self.metrics.mark(item.turn, "turn_failed")
            if item.result is not None and not item.result.done():
                item.result.set_exception(TimeoutError() if isinstance(exc, TimeoutError)
                                          else RuntimeError("message processing failed"))
            # Adapter exceptions may carry private request/response data.
            # Retain only the exception class, not its message or traceback.
            self.log.error(
                "Message processing failed (%s): turn=%s platform=%s modality=%s type=%s",
                self.errors, item.turn, item.message.platform,
                ("voice" if item.message.platform in ("discord_voice", "microphone")
                 else item.message.input_modality), type(exc).__name__)
            self._release_generation(item)
            # Notice is scoped to the original direct request; no extra LLM.
            if (item.operation is None and self.on_incident is not None and self.state == "RUNNING"
                    and item.message.direct_request and item.message.force_reply
                    and not item.delivery_started and item.valid()):
                try:
                    await asyncio.wait_for(self.on_incident(item.message, explain_incident(exc)), timeout=3.0)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    self.log.warning("Optional incident notice unavailable")
        finally:
            _CURRENT_WORK.reset(token)

    def _ready_candidates(self):
        if (self._abort or self._generating >= self.max_generating
                or len(self._active) >= self.max_active_turns):
            return ()
        voices = sum(item.voice_lane for item in self._active.values())
        candidates = self.queue.heads(limit=self.queue.maxsize, exclude=self._active_keys)
        for item in candidates:
            if not item.valid():
                self._expire_work(item)
        return tuple(item for item in candidates if item.valid() and
                     (not item.voice_lane or voices < self.max_voice_turns))

    def _admit(self, chosen):
        # Revalidate against current eligible heads: cancellation, new work,
        # or shutdown may occur while the semantic arbiter awaits a response.
        candidates = self._ready_candidates()
        if not candidates:
            return False
        if not any(item.turn == chosen for item in candidates):
            chosen = choose_ready(candidates)
        self.queue.choose(chosen)
        item = self.queue.get_nowait()
        self._active[item.turn] = item
        self._active_keys.add(item.interaction.conversation_key)
        item.phase = "generating"
        self._generating += 1
        item.task = asyncio.create_task(self._run_work(item), name=f"jade-turn-{item.turn}")
        item.task.add_done_callback(lambda task, item=item: self._finish_active(item, task))
        return True

    def _dispatch_ready(self):
        """Local-only admission helper; no inference when all heads fit."""
        while candidates := self._ready_candidates():
            if not self._admit(choose_ready(candidates)):
                break

    async def _process(self):
        # Only a genuinely contested free generation slot may need semantic
        # arbitration. Local priorities, aged/deadline work and stop/control
        # commands never wait for an arbitration request.
        while True:
            self._wake.clear()
            while candidates := self._ready_candidates():
                slots = min(self.max_generating - self._generating,
                            self.max_active_turns - len(self._active))
                chosen = choose_ready(candidates)
                from .turn_arbitration import semantic_candidates
                tied = semantic_candidates(candidates, slots=slots)
                if self.arbiter is not None and tied:
                    # No retry of a billable decision if the queue changes.
                    # Waking on new admission/cancellation also lets urgent
                    # local commands bypass a slow semantic choice.
                    self._wake.clear()
                    decision = asyncio.create_task(self.arbiter.choose(tied))
                    wake = None
                    signature = tuple(item.turn for item in tied)
                    try:
                        while True:
                            wake = asyncio.create_task(self._wake.wait())
                            done, _ = await asyncio.wait((decision, wake), return_when=asyncio.FIRST_COMPLETED)
                            if decision in done:
                                chosen = decision.result()
                                break
                            current = self._ready_candidates()
                            current_slots = min(self.max_generating - self._generating,
                                                self.max_active_turns - len(self._active))
                            current_tied = semantic_candidates(current, slots=current_slots)
                            # Completion of a delivery can wake the dispatcher
                            # without changing the genuinely contested heads.
                            # Keep that already-running choice, don't pay twice.
                            if tuple(item.turn for item in current_tied) != signature:
                                chosen = None
                                break
                            self._wake.clear()
                    finally:
                        tasks = tuple(task for task in (decision, wake) if task is not None)
                        for task in tasks:
                            if not task.done():
                                task.cancel()
                        await asyncio.gather(*tasks, return_exceptions=True)
                    current = self._ready_candidates()
                    if not current:
                        break
                    # A decision and a queue change can become ready in the
                    # same event-loop iteration. Never use a stale choice for
                    # a different set of contested conversation heads.
                    current_tied = semantic_candidates(current, slots=min(
                        self.max_generating - self._generating,
                        self.max_active_turns - len(self._active)))
                    if chosen is None or tuple(item.turn for item in current_tied) != signature:
                        chosen = choose_ready(current)
                if not self._admit(chosen):
                    break
            await self._wake.wait()
