"""Offline tests for the bounded avatar control protocol."""
from io import StringIO
import json
import unittest
from unittest.mock import Mock, call, patch

try:
    from src.jade_runtime.avatar_renderer import (AvatarControls, EXPRESSIONS, NEUTRAL_EXPRESSION,
                                   _apply_expression, _read_commands)
except ModuleNotFoundError as exc:
    if exc.name not in {"src.jade_runtime.avatar_renderer"}:
        raise
    AvatarControls = None


@unittest.skipIf(AvatarControls is None, "Live2D renderer omitted from this preview")
class AvatarControlsTests(unittest.TestCase):
    def test_outfit_discrete_persistent_and_independent(self):
        from src.jade_runtime.avatar_renderer import _animate
        controls = AvatarControls()
        self.assertEqual(controls.outfit(), 0)
        controls.accept('{"type":"expression","value":"Sad"}')
        for value in ("base", "green", "winter", "gothic"):
            self.assertTrue(controls.accept(json.dumps({"type": "outfit", "value": value})))
            if value == "winter":
                self.assertEqual(controls.outfit(), 3)
        for value in ("other", 0.5, None, False, [], {}):
            self.assertFalse(controls.accept(json.dumps({"type": "outfit", "value": value})))
        model = Mock()
        model.IsMotionFinished.return_value = False
        _animate(model, controls.take_expression(), .03, .5, controls.outfit())
        self.assertEqual(model.mock_calls, [call.ResetExpressions(), call.SetExpression("Sad"),
                                            call.IsMotionFinished(),
                                            call.Update(.03), call.SetParamById("ParamJadeOutfit", 2.0),
                                            call.SetParamById("ParamMouthOpenY", .5)])
        self.assertEqual(controls.outfit(), 2)
        self.assertEqual(AvatarControls("base").outfit(), 1)

    def test_expression_is_bounded_coalesced_and_independent_of_mouth(self):
        controls = AvatarControls()
        for name in (*EXPRESSIONS, NEUTRAL_EXPRESSION):
            self.assertTrue(controls.accept(json.dumps({"type": "expression", "value": name})))
            self.assertEqual(controls.take_expression(), name)
            self.assertIsNone(controls.take_expression())
        for name in (None, True, 1, [], {}, "smile", "../../Smile", "x" * 1000):
            self.assertFalse(controls.accept(json.dumps({"type": "expression", "value": name})))
        self.assertIsNone(controls.take_expression())
        self.assertTrue(controls.accept('{"type":"expression","value":"Sad"}'))
        self.assertTrue(controls.accept('{"type":"mouth","value":0.8}'))
        self.assertTrue(controls.accept('{"type":"expression","value":"Smile"}'))
        self.assertEqual(controls.take_expression(), "Smile")
        self.assertEqual(controls.level(), 0.8)

    def test_only_declared_motion_groups_then_apply_the_audio_level_last(self):
        from src.jade_runtime.avatar_renderer import _animate, INTENT_GROUPS
        controls = AvatarControls()
        for value, index in (("Sad", 0), ("../../Idle", 0), ([], 0), ("sad", True),
                             ("sad", -1), ("sad", 2), ("sad", "1")):
            self.assertFalse(controls.accept(json.dumps({"type": "motion", "value": value, "variant": index})))
        self.assertIsNone(controls.take_expression())
        for label, group in INTENT_GROUPS.items():
            for i in (0, 1):
                self.assertTrue(controls.accept(json.dumps({"type": "motion", "value": label, "variant": i})))
                self.assertTrue(controls.accept('{"type":"mouth","value":0.8}'))
                model = Mock()
                _animate(model, controls.take_expression(), 0.04, controls.level())
                self.assertEqual(model.mock_calls, [
                    call.ResetExpressions(), call.StartMotion(group, i, 3),
                    call.Update(0.04), call.SetParamById("ParamMouthOpenY", 0.8)])
        _animate(model, NEUTRAL_EXPRESSION, 0.04, 0)
        model.StartMotion.assert_called_with("Idle", 0, 3)

    def test_expression_replaces_overlay_and_neutral_clears_it(self):
        model = Mock()
        _apply_expression(model, "Smile")
        self.assertEqual(model.mock_calls, [call.ResetExpressions(), call.SetExpression("Smile")])
        model.reset_mock()
        _apply_expression(model, NEUTRAL_EXPRESSION)
        self.assertEqual(model.mock_calls, [call.ResetExpressions()])
        model.reset_mock()
        with self.assertRaises(ValueError):
            _apply_expression(model, "unknown")
        model.ResetExpressions.assert_not_called()

    def test_mouth_values_and_expiration(self):
        controls = AvatarControls()
        with patch("src.jade_runtime.avatar_renderer.time.monotonic", return_value=10.0):
            self.assertTrue(controls.accept('{"type":"mouth","value":0.75}'))
        self.assertEqual(controls.level(now=10.4), 0.75)
        self.assertEqual(controls.level(now=10.6), 0.0)

    def test_rejects_bad_values_and_oversized_commands(self):
        controls = AvatarControls()
        for command in ('{}', 'null', '{', '{"type":"mouth","value":true}',
                        '{"type":"mouth","value":NaN}',
                        '{"type":"mouth","value":1.1}',
                        '{"type":"mouth","value":-0.1}',
                        '{"type":"mouth","value":' + '9' * 900 + '}', 'x' * 1025):
            self.assertFalse(controls.accept(command))
        self.assertEqual(controls.level(), 0.0)

    def test_eof_stops_and_long_line_cannot_inject_a_command_suffix(self):
        controls = AvatarControls()
        stream = StringIO('x' * 1025 + '{"type":"mouth","value":1}\n')
        _read_commands(stream, controls)
        self.assertTrue(controls.stopped.is_set())
        self.assertEqual(controls.level(), 0.0)

    def test_stop_command(self):
        controls = AvatarControls()
        self.assertTrue(controls.accept('{"type":"stop"}'))
        self.assertTrue(controls.stopped.is_set())


if __name__ == "__main__":
    unittest.main()
