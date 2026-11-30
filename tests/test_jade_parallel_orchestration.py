"""Deterministic offline tests for the real parallel Runtime."""
import asyncio
import unittest

from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.messages import Incoming
from src.jade_runtime.orchestrator import Runtime


def source(channel, text, *, platform="mobile", direct=True, message_id=""):
    return Incoming(platform, "Fixture", text, channel=channel, force_reply=True,
                    direct_request=direct, message_id=message_id)


async def signal(event):
    await asyncio.wait_for(event.wait(), 2)


class ParallelRuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_parallel_generations_and_same_conversation_order(self):
        entered = {name: asyncio.Event() for name in ("alpha", "beta", "next")}
        release = asyncio.Event()
        replies = []
        calls = []

        class Backend:
            async def complete(self, messages):
                content = messages[-1]["content"]
                label = next(name for name in entered if content.endswith(name))
                calls.append(label)
                entered[label].set()
                if label == "alpha":
                    await release.wait()
                return "Réponse " + label

        async def deliver(reply):
            replies.append(reply.source.text)

        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver, max_generating=2)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        first = await runtime.submit(source("a", "alpha"))
        second = await runtime.submit(source("a", "next"))
        other = await runtime.submit(source("b", "beta"))
        await signal(entered["alpha"])
        await signal(entered["beta"])
        await asyncio.wait_for(other.finished, 2)
        self.assertFalse(entered["next"].is_set())
        self.assertFalse(first.finished.done())
        self.assertEqual(replies, ["beta"])
        release.set()
        await asyncio.wait_for(runtime.idle(), 2)
        self.assertEqual(replies, ["beta", "alpha", "next"])
        self.assertEqual(calls, ["alpha", "beta", "next"])
        self.assertTrue(second.finished.done())

    async def test_delivery_does_not_hold_generation_slot_and_context_is_local(self):
        listening = asyncio.Event()
        release = asyncio.Event()
        second_delivered = asyncio.Event()
        checks = []

        class Backend:
            async def complete(self, messages):
                return "ok"

        async def deliver(reply):
            self.assertTrue(runtime.current_valid())
            runtime.mark_timing("owned_delivery")
            if reply.source.platform == "microphone":
                listening.set()
                await release.wait()
                checks.append(("voice", runtime.current_valid()))
            else:
                second_delivered.set()
                checks.append(("text", runtime.current_valid()))

        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver, max_generating=1)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        audio = await runtime.submit(source("audio", "voix", platform="microphone"))
        await signal(listening)
        self.assertFalse(runtime.current_valid())  # No global active-turn authorization.
        self.assertEqual(runtime.concurrency_status()["generating"], 0)
        text = await runtime.submit(source("text", "question"))
        await signal(second_delivered)
        await asyncio.wait_for(text.finished, 2)
        self.assertFalse(audio.finished.done())
        release.set()
        await asyncio.wait_for(runtime.idle(), 2)
        self.assertEqual(checks, [("text", True), ("voice", True)])
        self.assertEqual(runtime.metrics.pending, {})
        for samples in runtime.metrics.samples.values():
            self.assertIn("owned_delivery", samples[-1])

    async def test_voice_lane_stays_serial_but_other_text_can_complete(self):
        release = asyncio.Event()
        first_started = asyncio.Event()
        second_started = asyncio.Event()
        text_done = asyncio.Event()
        class Backend:
            async def complete(self, messages):
                return "ok"

        async def deliver(reply):
            if reply.source.text == "first":
                first_started.set()
                await release.wait()
            elif reply.source.text == "second":
                second_started.set()
            else:
                text_done.set()
        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver, max_generating=2)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        await runtime.submit(source("voice-a", "first", platform="microphone"))
        await signal(first_started)
        await runtime.submit(source("voice-b", "second", platform="discord_voice"))
        await runtime.submit(source("text", "text"))
        await signal(text_done)
        self.assertFalse(second_started.is_set())
        release.set()
        await signal(second_started)
        await asyncio.wait_for(runtime.idle(), 2)

    async def test_queue_expiry_releases_capacity_and_cancel_only_own_work(self):
        gate, entered = asyncio.Event(), asyncio.Event()
        class Backend:
            async def complete(self, messages):
                if messages[-1]["content"].endswith("hold"):
                    entered.set()
                    await gate.wait()
                return "ok"

        async def deliver(reply):
            pass
        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver, max_queue=1, max_generating=1)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        first = await runtime.submit(source("a", "hold"))
        await signal(entered)
        future = asyncio.get_running_loop().create_future()
        pending = await runtime.submit(source("b", "expired"), result=future,
            deadline=asyncio.get_running_loop().time() + .03)
        with self.assertRaises(TimeoutError):
            await asyncio.wait_for(future, 2)
        self.assertTrue(pending.finished.done())
        self.assertEqual(runtime.queue.qsize(), 0)
        next_item = await runtime.submit(source("c", "next"))
        runtime.cancel_work(next_item)
        self.assertTrue(next_item.finished.done())
        self.assertFalse(first.cancelled)
        gate.set()
        await asyncio.wait_for(runtime.idle(), 2)

    async def test_cancel_before_task_start_cleans_accounting(self):
        async def deliver(reply):
            self.fail("cancelled turn delivered")
        class Backend:
            async def complete(self, messages):
                self.fail("cancelled turn generated")
        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        work = await runtime.submit(source("a", "hello"))
        runtime._dispatch_ready()  # No await between dispatch and cancellation.
        runtime.cancel_work(work)
        await asyncio.wait_for(work.finished, 2)
        await asyncio.wait_for(runtime.idle(), 2)
        self.assertEqual(runtime.concurrency_status()["active"], 0)
        self.assertEqual(runtime.concurrency_status()["generating"], 0)
        self.assertEqual(runtime.metrics.pending, {})

    async def test_parallel_private_operation_cannot_deliver_other_turn(self):
        hold, entered = asyncio.Event(), asyncio.Event()
        outputs = []
        class Backend:
            async def complete(self, messages):
                return "ok"
        async def deliver(reply):
            outputs.append(reply.source.channel)
        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver, max_generating=2)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        async def operation(item):
            entered.set()
            await hold.wait()
            return "private result"
        future = asyncio.get_running_loop().create_future()
        private = await runtime.submit_operation(source("private", "op"), operation, result=future)
        await signal(entered)
        text = await runtime.submit(source("public", "question"))
        await asyncio.wait_for(text.finished, 2)
        self.assertEqual(outputs, ["public"])
        self.assertFalse(future.done())
        hold.set()
        self.assertEqual(await asyncio.wait_for(future, 2), "private result")
        await asyncio.wait_for(private.finished, 2)


    async def test_no_semantic_call_when_heads_fit_and_local_priority_is_clear(self):
        from src.jade_runtime.orchestrator import Work
        from src.jade_runtime.turn_arbitration import choose_ready, semantic_candidates
        items = [Work(source("a", "ordinary", direct=False), turn=1),
                 Work(source("b", "direct", direct=True), turn=2)]
        self.assertEqual(choose_ready(items), 2)
        self.assertEqual(semantic_candidates(items, slots=1), ())
        items = [Work(source("a", "first"), turn=1), Work(source("b", "second"), turn=2)]
        self.assertEqual(semantic_candidates(items, slots=2), ())
        self.assertEqual(len(semantic_candidates(items, slots=1)), 2)
        command = Work(source("c", "!jade-action confirmer 12345678"), turn=3)
        self.assertEqual(choose_ready([*items, command]), 3)
        self.assertEqual(semantic_candidates([*items, command], slots=1), ())


    async def test_classic_busy_discards_instead_of_queueing_and_live_remains_available(self):
        from src.jade_runtime.orchestrator import BusyTurn
        speaking, release, other_delivered = asyncio.Event(), asyncio.Event(), asyncio.Event()
        seen = []
        class Backend:
            async def complete(self, messages):
                seen.append(messages[-1]["content"])
                return "ok"

        async def deliver(reply):
            if reply.source.platform == "twitch":
                speaking.set()
                await release.wait()
            else:
                other_delivered.set()

        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver,
                          max_generating=2, drop_classic_busy=True)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        turn = await runtime.submit(source("chat", "chosen", platform="twitch"))
        await signal(speaking)
        self.assertTrue(runtime.classic_busy("twitch", "chat"))
        for text in ("ignored one", "ignored two", "ignored three"):
            with self.assertRaises(BusyTurn):
                await runtime.submit(source("chat", text, platform="twitch"))
        self.assertEqual(runtime.queue.qsize(), 0)
        self.assertEqual(runtime.ignored_classic, 3)
        other = await runtime.submit(source("mobile", "independent"))
        await asyncio.wait_for(other.finished, 2)
        self.assertTrue(other_delivered.is_set())
        self.assertFalse(turn.finished.done())
        release.set()
        await asyncio.wait_for(turn.finished, 2)
        self.assertFalse(runtime.classic_busy("twitch", "chat"))
        next_turn = await runtime.submit(source("chat", "new", platform="twitch"))
        await asyncio.wait_for(next_turn.finished, 2)
        self.assertEqual(len(seen), 3)
        self.assertFalse(any("ignored" in line for line in seen))

    async def test_discord_classic_room_is_shared_but_live_operation_not_dropped(self):
        from src.jade_runtime.orchestrator import BusyTurn
        gate, entered = asyncio.Event(), asyncio.Event()
        class Backend:
            async def complete(self, messages):
                entered.set()
                await gate.wait()
                return "ok"
        runtime = Runtime(Dialogue(Backend(), "Jade"), lambda reply: asyncio.sleep(0),
                          max_generating=2, drop_classic_busy=True)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        voice = await runtime.submit(source("room", "first", platform="discord_voice"))
        await signal(entered)
        with self.assertRaises(BusyTurn):
            await runtime.submit(source("room", "not read", platform="discord"))
        live_result = asyncio.get_running_loop().create_future()
        operation = await runtime.submit_operation(source("private", "native live"), 
            lambda item: asyncio.sleep(0, result="ok"), result=live_result)
        self.assertEqual(await asyncio.wait_for(live_result, 2), "ok")
        await asyncio.wait_for(operation.finished, 2)
        runtime.cancel_work(voice)
        await asyncio.wait_for(voice.finished, 2)
        self.assertFalse(runtime.classic_busy("discord", "room"))


    async def test_declared_non_streaming_chat_never_reserves_early_speech(self):
        from src.jade_runtime.provider_contracts import AdapterDeclaration
        delivered = []
        class Backend:
            jade_contract = AdapterDeclaration("chat")
            async def complete(self, messages):
                return "Réponse complète"
            async def complete_stream(self, messages):
                raise AssertionError("stream not declared")
                yield ""
        async def deliver(reply):
            delivered.append((reply.text, reply.spoken))
        def early(_source):
            self.fail("early speech selected without streaming capability")
        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver, on_stream_start=early)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        await runtime.submit(source("voice", "question", platform="discord_voice"))
        await asyncio.wait_for(runtime.idle(), 2)
        self.assertEqual(delivered, [("Réponse complète", False)])

    async def test_private_provider_exception_message_is_not_logged(self):
        class Backend:
            async def complete(self, messages):
                raise RuntimeError("synthetic-confidential-marker")
        async def deliver(reply):
            self.fail("failed provider produced reply")
        runtime = Runtime(Dialogue(Backend(), "Jade"), deliver)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        with self.assertLogs(runtime.log, level="ERROR") as captured:
            await runtime.submit(source("private", "question"))
            await asyncio.wait_for(runtime.idle(), 2)
        self.assertIn("RuntimeError", str(captured.output))
        self.assertNotIn("synthetic-confidential-marker", str(captured.output))

    async def test_failed_buffered_discord_audio_never_enters_history_as_spoken(self):
        requests = []
        class Backend:
            async def complete(self, messages):
                requests.append(list(messages))
                return "unconfirmed-synthetic" if len(requests) == 1 else "confirmed-synthetic"
        async def deliver(reply):
            if reply.text == "unconfirmed-synthetic":
                raise RuntimeError("unconfirmed voice transport")
        dialogue = Dialogue(Backend(), "Jade")
        runtime = Runtime(dialogue, deliver)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop, graceful=False)
        await runtime.submit(source("voice", "first", platform="discord_voice", message_id="one"))
        await asyncio.wait_for(runtime.idle(), 2)
        await runtime.submit(source("voice", "second", platform="discord_voice", message_id="two"))
        await asyncio.wait_for(runtime.idle(), 2)
        self.assertEqual(len(requests), 2)
        self.assertNotIn("unconfirmed-synthetic", repr(requests[1]))
        self.assertIn("réponse vocale interrompue ou non diffusée", repr(requests[1]))
        history = dialogue.history[source("voice", "second", platform="discord_voice").history_key]
        self.assertIn("confirmed-synthetic", repr(history))
