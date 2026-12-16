import asyncio
import unittest

from src.jade_runtime.conversation_mood import ConversationMood, LiveExpressionEvidence
from src.jade_runtime.dialogue import Dialogue
from src.jade_runtime.intent_engine import INTENTS
from src.jade_runtime.live_voice import FRIPONNE_PACE_PROMPT
from src.jade_runtime.messages import Incoming
from src.jade_runtime.orchestrator import Runtime
from src.jade_runtime.voice_identity import live_intent_direction


class MoodTests(unittest.TestCase):
    def test_decays_without_a_task_and_does_not_follow_the_user_into_another_thread(self):
        now = 0
        mood = ConversationMood(clock=lambda: now, capacity=2)
        mood.expressed("a", "excited")
        before = mood.current("a")
        self.assertIn("enthousiaste", mood.prompt("a"))
        self.assertEqual(mood.prompt("b"), "")
        now += 45
        self.assertAlmostEqual(mood.current("a").strength, before.strength / 2)
        mood.expressed("a", "excited")
        self.assertGreater(mood.current("a").strength, before.strength)
        mood.expressed("a", "neutral")
        self.assertLess(mood.current("a").strength, .3)
        mood.expressed("a", "sad")
        self.assertNotIn("enthousiaste", mood.prompt("a"))
        now += 480
        self.assertEqual(mood.prompt("a"), "")
        for key in "xyz":
            mood.expressed(key, "surprised")
        self.assertEqual(mood.prompt("x"), "")
        now += 20
        self.assertEqual(mood.prompt("z"), "")

    def test_playback_and_expression_need_to_match_the_same_reply(self):
        evidence = LiveExpressionEvidence()
        evidence.input("a")
        evidence.intent = "excited"
        evidence.playback("playing")
        self.assertIsNone(evidence.take())
        evidence.playback("interrupted")
        evidence.output = True
        self.assertIsNone(evidence.take())
        evidence.input("b")
        evidence.output = True
        evidence.playback("playing")
        self.assertIsNone(evidence.take())
        evidence.intent = "curious"
        self.assertEqual(evidence.take(), "curious")
        evidence.playback("playing")
        self.assertIsNone(evidence.take())

    def test_each_performance_keeps_its_pace_without_a_generic_label(self):
        self.assertEqual(live_intent_direction("friponne", "unknown"), FRIPONNE_PACE_PROMPT)
        directions = {live_intent_direction("friponne", key) for key in INTENTS}
        self.assertEqual(len(directions), len(INTENTS))
        self.assertTrue(all(d.startswith(FRIPONNE_PACE_PROMPT) for d in directions))
        self.assertIn("consonnes", live_intent_direction("friponne", "angry"))
        self.assertNotIn("rap god", live_intent_direction("friponne", "angry", pace="lent"))


class MoodDeliveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_a_delivered_reply_modulates_the_next_turn(self):
        class Model:
            async def complete(self, messages):
                self.seen = messages
                return "[INTENT:playful] Oh, bien vu !"

        success = False

        async def send(reply):
            if not success:
                raise OSError("offline")

        model = Model()
        dialogue = Dialogue(model, "Tu es Jade.")
        runtime = Runtime(dialogue, send)
        await runtime.start()
        self.addAsyncCleanup(runtime.stop)
        item = Incoming("mobile", "Goldaj", "Salut", channel="thread", force_reply=True)
        for success in (False, True, True):
            work = await runtime.submit(item)
            await asyncio.wait_for(work.finished, 4)
            self.assertEqual(bool(dialogue.mood.prompt(item.history_key)), success)
        self.assertIn("Humeur récente de Jade", str(model.seen))
        dialogue._remove(item.history_key)
        self.assertEqual(dialogue.mood.prompt(item.history_key), "")
