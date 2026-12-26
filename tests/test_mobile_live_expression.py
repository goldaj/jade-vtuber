import asyncio
import unittest
from unittest.mock import patch

from src.jade_runtime.intent_engine import INTENTS
from src.jade_runtime.live_config import DECISION_QUESTION
from src.jade_runtime.live_expression import MobileLiveExpression


def segment(role, text, start):
    return {"role": role, "text": text, "segment_id": str(start), "event_ids": [str(start)],
            "start_ms": start, "end_ms": start + 75}


def decision(source, intent, *, kind=None, name=DECISION_QUESTION):
    direction = "input" if source["role"] == "user" else "output"
    return {"type": "decision.event", "trigger_id": "trigger", "delegation_id": None,
            "source_event_type": kind or f"session.{direction}_transcript.delta",
            "source_event_id": source["event_ids"][-1],
            "event": {"type": "decision.completed", "decision": {"answers": [
                {"type": "choice", "name": name, "choice": intent},
            ]}}}


class MobileExpressionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.events = []
        self.requests = []
        self.result = {"intent": "playful", "variant": "A"}

        async def choose(messages):
            self.requests.append(messages)
            return self.result

        async def publish(event):
            self.events.append(event)

        self.director = MobileLiveExpression(choose, publish, lambda: True, gather_seconds=0)

    async def test_direct_decision_and_late_deltas_never_replay_the_same_pilot(self):
        self.director.decisions = True
        user = segment("user", "Fais-moi signe.", 80)
        await self.director.observe([user])
        item = decision(user, "tender")
        item["event"]["decision"]["answers"][:0] = [
            {"type":"choice", "name":"jade_side","choice":"left"},
            {"type":"choice", "name":"jade_gesture","choice":"wave"},
        ]
        await self.director.decision(item,[user])
        reply = segment("assistant","Coucou !",245)
        await self.director.observe([user,reply])
        await self.director.decision(item,[user,reply])
        await self.director.decision(decision(reply,"curious"),[user,reply])
        choices = [e for e in self.events if e["type"]=="live_intent"]
        self.assertEqual(choices, [{"type":"live_intent","intent":"tender","turn_id":"face-1",
                                    "gesture":{"value":"wave","side":"left"}}])
        self.assertEqual(self.requests, [])

    async def test_normal_conversation_uses_one_model_choice_per_reply_for_every_intent(self):
        transcript = []
        for i, intent in enumerate(sorted(INTENTS)):
            self.result = {"intent": intent, "variant": None}
            transcript.append(segment("user", "Et ensuite ?", i * 2000))
            await self.director.observe(transcript)
            self.assertEqual(self.events[-1]["type"], "intent_pending")
            turn_id = self.events[-1]["turn_id"]
            transcript.append(segment("assistant", "Voilà ce que j'en pense.", i * 2000 + 500))
            await self.director.observe(transcript)
            await self.director.observe(transcript)
            await self.director.task
            self.assertEqual(self.events[-1], {"type": "live_intent", "turn_id": turn_id, "intent": intent})
            self.assertEqual(len(self.events), (i + 1) * 2)
            self.assertEqual(len(self.requests), i + 1)

    async def test_interruption_cancels_stale_result_and_delegation_cannot_replace_the_new_turn(self):
        first = [segment("user", "Refais la première.", 100), segment("assistant", "Voilà.", 500)]
        await self.director.observe(first)
        task = self.director.task
        following = first + [segment("user", "Et maintenant l'autre.", 1200)]
        await self.director.observe(following)
        await asyncio.gather(task, return_exceptions=True)
        await self.director.delegated(following, intent="sad", input_events=["100"], delegation_id="previous")
        self.assertEqual([e["type"] for e in self.events], ["intent_pending", "intent_pending"])
        await self.director.delegated(following, intent="reassuring", input_events=["1200"], delegation_id="current")
        await self.director.observe(following)
        self.assertEqual(self.events[-1], {"type":"live_intent", "turn_id":"face-2", "intent":"reassuring"})
        self.assertEqual(self.requests, [])

    async def test_delegated_reply_owns_face_even_after_acknowledgement_and_delayed_echo(self):
        question = segment("user", "Vérifie ça.", 100)
        ack = segment("assistant", "Une seconde.", 350)
        transcript = [question, ack]
        await self.director.observe(transcript)
        await self.director.task
        self.assertEqual([r[-1]["text"] for r in self.requests], ["Une seconde."])
        for _ in range(2):
            await self.director.delegated(transcript, intent="angry", input_events=["100"], delegation_id="result")
        # A playback snapshot can repeat the acknowledgement before the reply is spoken.
        await self.director.observe(transcript)
        echo = segment("assistant", "C’est", 4900)
        transcript.append(echo)
        await self.director.observe(transcript)
        echo.update(text="C’est inacceptable.", end_ms=5370)
        await self.director.observe(transcript)
        self.assertEqual([r[-1]["text"] for r in self.requests], ["Une seconde."])
        self.assertEqual(self.events, [
            {"type":"intent_pending","turn_id":"face-1"},
            {"type":"live_intent","intent":"playful","variant":"A","turn_id":"face-1"},
            {"type":"intent_pending","turn_id":"face-2","continues_turn_id":"face-1"},
            {"type":"live_intent","intent":"angry","turn_id":"face-2","continues_turn_id":"face-1"},
        ])

    async def test_spontaneous_speech_can_start_a_turn_and_provider_failure_unblocks_audio(self):
        self.result = {"intent": "not-an-intent", "variant": None}
        await self.director.observe([segment("assistant","Pardon ?",300)])
        await self.director.task
        self.assertEqual(self.events, [{"type":"intent_pending","turn_id":"face-1"},
                                      {"type":"intent_unavailable","turn_id":"face-1"}])

    async def test_pause_inside_speech_then_new_spontaneous_reply(self):
        first = segment("assistant", "Je te raconte.", 200)
        await self.director.observe([first])
        await self.director.task
        first.update(text="Je te raconte. Tu vas comprendre.", end_ms=2500)
        await self.director.observe([first])
        self.assertEqual(len(self.events), 2)
        await self.director.observe([first, segment("assistant", "Ça me révolte.", 6000)])
        await self.director.task
        self.assertEqual([e["turn_id"] for e in self.events], ["face-1","face-1","face-2","face-2"])

    async def test_decisions_cover_all_intents_before_output_without_responses_or_variant(self):
        self.director.decisions = True
        transcript = []
        for i, intent in enumerate(sorted(INTENTS)):
            user = segment("user", "Je te raconte la suite.", i * 2000)
            # The sideband can deliver the trigger result before its source.
            await self.director.decision(decision(user, intent), transcript)
            transcript.append(user)
            await self.director.observe(transcript)
            self.assertEqual(self.events[-1], {"type": "live_intent", "turn_id": f"face-{i+1}",
                                               "intent": intent})
            reply = segment("assistant", "Voilà ce que j'en pense.", i * 2000 + 500)
            transcript.append(reply)
            await self.director.observe(transcript)
            await self.director.decision(decision(reply, "neutral"), transcript)
            self.assertEqual(len(self.events), (i + 1) * 2)
        self.assertEqual(self.requests, [])

    async def test_unfinished_input_and_stale_results_wait_for_native_output(self):
        self.director.decisions = True
        user = segment("user", "Ce n'est pas", 100)
        transcript = [user]
        await self.director.observe(transcript)
        stale = decision(user, "angry")
        await self.director.decision(decision(user, "pending"), transcript)
        user["event_ids"].append("user-finish")
        await self.director.observe(transcript)
        await self.director.decision(stale, transcript)
        await self.director.decision(decision(user, "angry", name="unrelated"), transcript)
        self.assertEqual([e["type"] for e in self.events], ["intent_pending"])
        reply = segment("assistant", "Prends ton temps.", 300)
        transcript.append(reply)
        await self.director.observe(transcript)
        task = self.director.task
        await self.director.decision(decision(reply, "reassuring"), transcript)
        await asyncio.gather(task, return_exceptions=True)
        self.assertEqual(self.events[-1], {"type": "live_intent", "intent": "reassuring", "turn_id": "face-1"})
        self.assertEqual(self.requests, [])

    async def test_native_choice_cancels_fallback_and_old_output_cannot_animate_new_turn(self):
        self.director.decisions = True
        transcript = [segment("user", "Autre chose.", 100), segment("assistant", "Je vois.", 500)]
        await self.director.observe(transcript)
        task = self.director.task
        transcript.append(segment("user", "Écoute plutôt.", 1300))
        await self.director.observe(transcript)
        await asyncio.gather(task, return_exceptions=True)
        await self.director.decision(decision(transcript[1], "angry"), transcript)
        self.assertEqual([e["type"] for e in self.events], ["intent_pending", "intent_pending"])
        transcript.append(segment("assistant", "D'accord.", 1550))
        with patch("src.jade_runtime.live_expression._DECISION_WAIT_SECONDS", 0):
            await self.director.observe(transcript)
            await self.director.task
        self.assertEqual(len(self.requests), 1)
        await self.director.decision(decision(transcript[-1], "curious"), transcript)
        self.assertEqual(self.events[-1]["intent"], "playful")
        self.assertEqual(len(self.events), 3)

    async def test_new_request_before_any_reply_retires_the_early_expression(self):
        self.director.decisions = True
        first = segment("user", "Bonne nouvelle !", 100)
        latest = segment("user", "Attends, il y a un problème.", 5400)
        await self.director.observe([first])
        await self.director.decision(decision(first, "excited"), [first])
        transcript = [first, latest]
        await self.director.observe(transcript)
        await self.director.decision(decision(first, "excited"), transcript)
        await self.director.decision(decision(latest, "serious"), transcript)
        transcript.append(segment("assistant", "Raconte-moi.", 5700))
        await self.director.observe(transcript)
        self.assertEqual([(e["turn_id"], e.get("intent")) for e in self.events],
                         [("face-1", None), ("face-1", "excited"),
                          ("face-2", None), ("face-2", "serious")])
        self.assertEqual(self.requests, [])

    async def test_delegation_has_its_own_intent_after_a_native_early_choice(self):
        self.director.decisions = True
        user = segment("user", "Vérifie ça.", 100)
        transcript = [user]
        await self.director.observe(transcript)
        await self.director.decision(decision(user, "curious"), transcript)
        transcript.append(segment("assistant", "Je vérifie.", 300))
        await self.director.observe(transcript)
        await self.director.delegated(transcript, intent="serious", input_events=["100"], delegation_id="tool")
        self.assertEqual(self.events[-1], {"type": "live_intent", "turn_id": "face-2", "intent": "serious",
                                           "continues_turn_id": "face-1"})
        self.assertEqual(self.requests, [])

    async def test_matching_delegation_reuses_the_preview_before_any_word_is_spoken(self):
        self.director.decisions = True
        user = segment("user", "Vérifie ça.", 100)
        await self.director.observe([user])
        await self.director.decision(decision(user, "serious"), [user])
        await self.director.delegated([user], intent="serious", input_events=["100"], delegation_id="tool")
        transcript = [user, segment("assistant", "Voici le résultat.", 1000)]
        await self.director.observe(transcript)
        self.assertEqual([e["type"] for e in self.events], ["intent_pending", "live_intent"])
        self.assertEqual(self.events[-1]["intent"], "serious")
        self.assertEqual(self.requests, [])

    async def test_newer_pending_output_blocks_an_older_decision_and_recovers_after_fallback_error(self):
        self.director.decisions = True
        self.result = {"intent": "invalid", "variant": None}
        reply = segment("assistant", "Je ne suis pas", 500)
        older = decision(reply, "angry")
        reply["event_ids"].append("newer")
        transcript = [reply]
        with patch("src.jade_runtime.live_expression._DECISION_WAIT_SECONDS", 0):
            await self.director.observe(transcript)
            await self.director.decision(decision(reply, "pending"), transcript)
            await self.director.decision(older, transcript)
            await self.director.task
        self.assertEqual([e["type"] for e in self.events], ["intent_pending", "intent_unavailable"])
        reply["event_ids"].append("latest")
        await self.director.decision(decision(reply, "reassuring"), transcript)
        self.assertEqual(self.events[-1], {"type": "live_intent", "turn_id": "face-1",
                                           "intent": "reassuring"})
