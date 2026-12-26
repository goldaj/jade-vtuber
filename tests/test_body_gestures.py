import unittest

from src.jade_runtime.body_contract import BodyCommand, BodyObservations, MotionStage
from src.jade_runtime.gestures import PILOTS, gesture_fields
from src.jade_runtime.intent_engine import INTENTS, IntentStreamParser, parse_reply
from src.jade_runtime.messages import Incoming


class BodyGestureTests(unittest.TestCase):
    def test_bounded_gesture_history_follows_rendered_evidence(self):
        clock = [0]
        body = BodyObservations(clock=lambda: clock[0])
        base = dict(
            version=1,
            instance="test_instance_g",
            model="r21",
            visible=True,
            phase="idle",
            intent="neutral",
            jointMotion=True,
            capabilities=["gesture"],
        )
        for name in PILOTS:
            for status in ("accepted", "started", "confirmed", "confirmed"):
                clock[0] += 1
                body.report(
                    {
                        **base,
                        "sequence": clock[0],
                        "performance": dict(value=name, side="left", status=status),
                    },
                    session="one",
                )
        self.assertEqual(body.snapshot()["recent_gestures"], tuple(PILOTS)[-3:])
        clock[0] += 1
        body.report({**base, "sequence": clock[0]}, session="two")
        self.assertNotIn("recent_gestures", body.snapshot())
        clock[0] += 91
        self.assertNotIn("jointMotion", body.snapshot())

    def test_fragmented_metadata_orthogonal_to_voice(self):
        for intent in INTENTS:
            for gesture in PILOTS:
                raw = f"[INTENT:{intent}|{gesture}|right] Voici la réponse."
                parser = IntentStreamParser()
                spoken = "".join(parser.feed(char) for char in raw) + parser.finish()
                self.assertEqual(spoken, "Voici la réponse.")
                self.assertEqual(parser.intent, intent)
                self.assertEqual(gesture_fields(parser), {"gesture": {"value": gesture, "side": "right"}})
                self.assertEqual(parse_reply(raw).gesture, parser.gesture)

    def test_no_invented_cue_from_emotion_or_quoted_action(self):
        for prefix in (
            "[INTENT:sad]",
            "[INTENT:sad|none]",
            "[INTENT:sad|unsupported]",
            "[INTENT:sad|wave|wrong]",
            "[INTENT:sad|wave|auto|again]",
        ):
            reply = parse_reply(prefix + " Un test [INTENT:excited|wave].")
            self.assertEqual(reply.intent, "sad")
            self.assertEqual(reply.text, "Un test.")
            self.assertFalse(gesture_fields(reply))

    def test_only_capable_renderers_claim_visible_gestures(self):
        states = BodyObservations()
        stage = MotionStage(states)
        source = Incoming("mobile", "alice", "Bravo", channel="hall")
        attrs = dict(
            version=1,
            model="r21",
            sequence=1,
            phase="idle",
            intent="serious",
            visible=True,
            capabilities=["gesture"],
        )
        for i, model in enumerate(("jade-3d", "r21")):
            key = "test_instance_" + str(i)
            states.report({**attrs, "model": model, "instance": key})
            stage.pulse(key, "hall")
        self.assertEqual(stage.request(source, BodyCommand("gesture", "wave"))["status"], "indisponible")
        key = "test_instance_2"
        states.report(dict(attrs, instance=key, jointMotion=True))
        stage.pulse(key, "hall")
        self.assertTrue(PILOTS.keys() <= set(stage.observation()["available"]["gesture"]))
        for name in PILOTS:
            self.assertEqual(stage.request(source, BodyCommand("gesture", name))["screens"], 1)
            (item,) = stage.pulse(key, "hall")
            self.assertEqual(item["command"]["value"], name)
            self.assertFalse(stage.pulse(key, "hall"))
            self.assertTrue(stage.finish(key, "hall", dict(id=item["id"], status="confirmed")))
        for invalid in [
            dict(model="jade-3d"),
            dict(performance={"name": "wave"}),
            dict(performance={"value": "moonwalk", "status": "confirmed", "side": "auto"}),
        ]:
            with self.assertRaises(ValueError):
                states.report({**attrs, "jointMotion": True, "instance": key, **invalid})
