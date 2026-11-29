"""Bounded message queue with explicit cancellation and shutdown."""
import asyncio
import logging
from dataclasses import dataclass, field, replace
from collections.abc import Awaitable, Callable
import time
from .dialogue import Dialogue
from .incidents import explain_incident
from .messages import Incoming, Reply
from .turn_logging import record_input, record_reply, record_outcome, record_delivery
from .session_logging import bind_turn, reset_turn, event
from .turn_arbitration import ArbitratingQueue, TurnArbiter
from .turn_metrics import TurnMetrics, bind_metrics, reset_metrics


@dataclass
class Work:
    message: Incoming
    deadline: float | None = None
    result: asyncio.Future | None = None
    cancelled: bool = False
    task: asyncio.Task | None = None
    turn: int = 0
    queued_at: float = field(default_factory=time.monotonic)
    finished: asyncio.Future | None = field(default=None, repr=False)
    delivery_started: bool = False
    # Trusted in-process operation, never supplied by a transport payload.
    # Live delegations share this worker without producing a second chat/TTS reply.
    operation: Callable | None = field(default=None, repr=False)

    def valid(self):
        return not self.cancelled and (self.deadline is None or
            asyncio.get_running_loop().time() < self.deadline)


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
                 on_incident=None, document_service=None, reminder_service=None):
        if not 1 <= max_queue <= 1024:
            raise ValueError("invalid queue limit")
        self.dialogue, self.on_reply = dialogue, on_reply
        self.on_stream_start = on_stream_start
        self.delivery_plan = delivery_plan
        self.memory_service = memory_service
        self.cross_channel = cross_channel
        self.web_service = web_service
        self.document_service = document_service
        self.reminder_service = reminder_service
        self.runtime_actions = None
        self.on_incident = on_incident
        self.queue = ArbitratingQueue(maxsize=max_queue)
        self.arbiter = TurnArbiter(dialogue.backend) if isinstance(dialogue, Dialogue) else None
        self.worker = None
        self.active = None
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
        self.worker = asyncio.create_task(self._process(), name="jade-consumer")

    async def submit(self, message: Incoming, *, deadline=None, result=None,
                     operation=None):
        if self.state != "RUNNING" or self.worker is None or self.worker.done():
            raise RuntimeError("runtime is not running")
        self._turn_sequence += 1
        item = Work(message, deadline, result, turn=self._turn_sequence,
                    finished=asyncio.get_running_loop().create_future(),
                    operation=operation)
        self.queue.put_nowait(item)
        self.metrics.begin(item.turn, message.platform,
                           "voice" if message.platform in ("discord_voice", "microphone")
                           else message.input_modality, item.queued_at)
        if message.preprocess_ms is not None:
            self.metrics.duration(item.turn, "stt_duration", message.preprocess_ms)
        return item

    async def submit_operation(self, message, operation, *, deadline=None, result=None):
        """Admit a backend operation with the normal fairness/cancellation rules.

        Its result is private to its caller. No on_reply, local TTS, avatar,
        chat delivery or automatic conversation persistence is run here.
        """
        if not callable(operation):
            raise ValueError("operation must be callable")
        return await self.submit(message, deadline=deadline, result=result,
                                 operation=operation)

    async def prepare_turn(self, incoming, *, turn_id=0, commands=True,
                           on_timing=None, valid=lambda: True):
        """Resolve the current verified identity, policies and capabilities once.

        Native Live session seeding uses commands=False: an opening event is
        not a human request and must never write a memory or invoke an action.
        """
        prepared = PreparedTurn()
        if self.runtime_actions is not None:
            prepared.runtime_note = self.runtime_actions.note()
            if commands:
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
                if identity is not None:
                    feedback = await asyncio.to_thread(identity.feedback, incoming)
                    if feedback is not None and feedback[0] is not None:
                        result, version = feedback
                        prepared.command_reply = Reply(incoming, result.text, identity_revision=version)
                if prepared.command_reply is None:
                    prepared.command_reply = await self.memory_service.command(incoming)
            if prepared.command_reply is None:
                prepared.memory_context = await self.memory_service.context_for(incoming)
                prepare = getattr(self.memory_service, "prepare_memory_action", None)
                if callable(prepare):
                    prepared.memory_action = await prepare(incoming)
                if isinstance(self.dialogue, Dialogue):
                    async def load_history():
                        return await self.memory_service.history_for(incoming)
                    prepared.history_loader = load_history
            event("turn_stage", stage="memory_end",
                  memory_tool_available=prepared.memory_action is not None)
            if on_timing:
                on_timing("memory_end")
        if prepared.command_reply is None and self.cross_channel is not None:
            resumed = await self.cross_channel.context_for(incoming)
            if resumed:
                prepared.memory_context = (prepared.memory_context + "\n" + resumed).strip()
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
            result = await item.operation(item)
            if not item.valid():
                raise TimeoutError("message expired")
            if item.result is not None and not item.result.done():
                item.result.set_result(result)
            self.mark_timing("turn_complete")
            event("external_operation_complete")
        except BaseException as exc:
            self.mark_timing("turn_cancelled" if isinstance(
                exc, asyncio.CancelledError) else "turn_failed")
            raise
        finally:
            reset_metrics(metrics_token)
            reset_turn(context_token)

    def cancel_work(self, item):
        if item.cancelled:
            return
        item.cancelled = True
        if item.task is not None and not item.task.done():
            item.task.cancel()
        if item.result is not None and not item.result.done():
            item.result.cancel()
        if item.task is None and item.finished is not None and not item.finished.done():
            item.finished.set_result(None)
        if item.task is None:
            self.metrics.end(item.turn, "cancelled")

    def _expire_work(self, item):
        if item.cancelled:
            return
        item.cancelled = True
        if item.result is not None and not item.result.done():
            item.result.set_exception(TimeoutError("message expired"))
        if item.task is not None and not item.task.done():
            item.task.cancel()

    def begin_shutdown(self):
        if self.state == "STOPPED":
            return
        if self._abort:
            return
        self.state = "STOPPING"
        self._abort = True
        if self.active is not None:
            self.cancel_work(self.active)
        self._discard_pending()

    def _discard_pending(self):
        while True:
            try:
                item = self.queue.get_nowait()
            except asyncio.QueueEmpty:
                break
            try:
                if item is not None:
                    self.cancel_work(item)
            finally:
                self.queue.task_done()

    async def idle(self):
        await self.queue.join()

    def current_valid(self):
        return not self._abort and self.active is not None and self.active.valid()

    def mark_timing(self, stage):
        """Optional local timing: no message content or participant identity."""
        item = self.active
        if item is not None:
            self.metrics.mark(item.turn, stage)
        if item is not None and self.latency_log.isEnabledFor(logging.INFO):
            # Only technical routing metadata and monotonic elapsed time;
            # never record participants, raw speech or message content.
            self.latency_log.info(
                "turn=%d platform=%s modality=%s stage=%s since_queue_ms=%.1f",
                item.turn, item.message.platform,
                ("voice" if item.message.platform in ("discord_voice", "microphone")
                 else item.message.input_modality),
                stage, (time.monotonic() - item.queued_at) * 1000)

    async def stop(self, *, graceful=True, timeout=5.0):
        async with self._stop_lock:
            if self.worker is None:
                self.state = "STOPPED"
                return
            self.state = "STOPPING"
            end = asyncio.get_running_loop().time() + timeout
            if graceful:
                try:
                    await asyncio.wait_for(self.queue.join(), timeout=max(0, end - asyncio.get_running_loop().time()))
                except TimeoutError:
                    self.begin_shutdown()
            else:
                self.begin_shutdown()
            self._discard_pending()
            worker = self.worker
            # Allow cancellation cleanup (notably audio process termination) to
            # finish before cancelling the worker that is awaiting this task.
            active = self.active
            if active is not None and active.task is not None and not active.task.done():
                done, _ = await asyncio.wait({active.task}, timeout=max(0, end - asyncio.get_running_loop().time()))
                if not done:
                    raise TimeoutError("active work did not stop")
            if not worker.done():
                worker.cancel()
            done, _ = await asyncio.wait({worker}, timeout=max(0, end - asyncio.get_running_loop().time()))
            if not done:
                raise TimeoutError("runtime worker did not stop")
            if not worker.cancelled():
                worker.result()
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
                    and callable(getattr(self.dialogue.backend, "complete_stream", None))):
                turn = self.on_stream_start(item.message)
            if command_reply is not None:
                reply = command_reply
            elif turn is None:
                if isinstance(self.dialogue, Dialogue):
                    reply = await self.dialogue.respond(item.message, valid=item.valid,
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
            if reply is None and turn is not None:
                await turn.abort()
                turn = None
            if turn is not None:
                await turn.finish_input()
            if reply is None:
                self.mark_timing("no_reply")
                record_outcome(item.turn, "no_reply")
            else:
                destinations = (self.delivery_plan(reply) if self.delivery_plan is not None
                                else ("console_text",))
                record_reply(item.turn, reply, destinations)
            if item.result is not None and not item.result.done():
                if reply is None:
                    item.result.set_exception(RuntimeError("message not accepted"))
                else:
                    item.result.set_result(reply.text)
            if reply is not None and item.valid():
                self.mark_timing("delivery_start")
                try:
                    item.delivery_started = True
                    await self.on_reply(replace(reply, spoken=True) if turn is not None else reply)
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
            if (reply is not None and played and command_reply is None and item.valid()
                    and self.memory_service is not None):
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
            raise
        finally:
            reset_metrics(metrics_token)
            reset_turn(context_token)

    async def _process(self):
        while True:
            # Interleaved sources compete on content and recency, never on transport.
            # Heads preserve the order of each independent conversation.
            if self.arbiter is not None and self.queue.qsize() >= 2:
                choice = await self.arbiter.choose(self.queue.heads())
                if choice is not None:
                    self.queue.choose(choice)
            item = await self.queue.get()
            self.active = item
            timer = None
            try:
                if not item.valid():
                    raise TimeoutError("message expired")
                item.task = asyncio.create_task(self._execute(item))
                if item.deadline is None:
                    await item.task
                else:
                    timer = asyncio.get_running_loop().call_at(item.deadline, self._expire_work, item)
                    await item.task
            except asyncio.CancelledError:
                if item.task is not None and not item.task.done():
                    item.task.cancel()
                if item.result is not None and not item.result.done():
                    item.result.cancel()
                if asyncio.current_task().cancelling():
                    raise
            except Exception as exc:
                self.errors += 1
                if item.result is not None and not item.result.done():
                    item.result.set_exception(TimeoutError() if isinstance(exc, TimeoutError)
                                              else RuntimeError("message processing failed"))
                self.log.exception(
                    "Message processing failed (%s): turn=%s platform=%s modality=%s",
                    self.errors, item.turn, item.message.platform,
                    ("voice" if item.message.platform in ("discord_voice", "microphone")
                     else item.message.input_modality))
                # NEW-20: describe ONLY failed direct requests before a reply
                # was handed off. Never send a second message after a delivery
                # attempt, during cancellation, or for unsolicited group chat.
                if (item.operation is None and self.on_incident is not None and self.state == "RUNNING"
                        and item.message.direct_request and item.message.force_reply
                        and not item.delivery_started and item.valid()):
                    try:
                        await asyncio.wait_for(
                            self.on_incident(item.message, explain_incident(exc)),
                            timeout=3.0)
                    except asyncio.CancelledError:
                        if asyncio.current_task().cancelling():
                            raise
                    except Exception:
                        # A failed notification is never a retry of the model,
                        # nor a reason to block the next conversation.
                        self.log.warning("Optional incident notice unavailable")
            finally:
                if timer is not None:
                    timer.cancel()
                self.metrics.end(item.turn, "cancelled" if item.cancelled else "complete")
                self.active = None
                self.queue.task_done()
                if item.finished is not None and not item.finished.done():
                    item.finished.set_result(None)
