import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from src.jade_runtime.config import Settings
from src.jade_runtime.intent_engine import INTENTS
from src.jade_runtime.openai_services import OpenAIServices
from src.jade_runtime.responses_chat import ResponsesChat


def completed(intent):
    return {"status": "completed", "usage": {"input_tokens": 40, "output_tokens": 12},
            "output_text": json.dumps({"intent": intent})}


class LiveExpressionProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_native_reply_uses_context_and_strict_visual_contract(self):
        create = AsyncMock(return_value=completed("reassuring"))
        provider = OpenAIServices(Settings(), client=SimpleNamespace(responses=SimpleNamespace(create=create)))
        context = [{"role": "user", "text": "old discarded turn"}] * 8 + [
            {"role": "user", "text": "Je suis triste. " + "x" * 800 + " Reste avec moi."},
            {"role": "assistant", "text": "Je suis là, prends ton temps."},
        ]
        with patch("src.jade_runtime.responses_chat.record_model_usage") as usage, \
                patch("src.jade_runtime.responses_chat.event") as log:
            decision = await provider.select_live_expression(context)
        self.assertEqual(decision, {"intent": "reassuring", "variant": None})
        args = create.await_args.kwargs
        self.assertFalse(args["store"])
        self.assertNotIn("tools", args)
        self.assertEqual(args["model"], provider.settings.model)
        self.assertTrue(args["text"]["format"]["strict"])
        schema = args["text"]["format"]["schema"]
        self.assertEqual(set(schema["properties"]["intent"]["enum"]), INTENTS)
        self.assertEqual(set(schema["properties"]), {"intent", "gesture", "side"})
        supplied = json.loads(args["input"][0]["content"])
        self.assertLessEqual(len(supplied), 6)
        self.assertLessEqual(len(supplied[-2]["text"]), 480)
        self.assertEqual(supplied[-1], context[-1])
        self.assertTrue(supplied[-2]["text"].endswith("Reste avec moi."))
        usage.assert_called_once_with(40, 12)
        log.assert_any_call("openai_raw_response", operation="responses.live_expression",
                            provider_event=None, response=create.return_value)
        self.assertNotIn("prends ton temps", str(log.call_args_list))

    async def test_incomplete_visual_decision_is_traced_before_validation(self):
        response = {"status": "incomplete", "output_text": '{"intent":', "usage": {}}
        create = AsyncMock(return_value=response)
        provider = ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)), Settings())
        with patch("src.jade_runtime.responses_chat.event") as log, self.assertRaises(RuntimeError):
            await provider.select_live_expression([{"role": "assistant", "text": "Bonjour."}])
        log.assert_any_call("openai_raw_response", operation="responses.live_expression",
                            provider_event=None, response=response)
        create.assert_awaited_once()

    async def test_demo_cannot_pin_the_letter(self):
        for label in ("playful", "angry", "surprised"):
            with self.subTest(intent=label):
                create = AsyncMock(return_value=completed(label))
                provider = ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)), Settings())
                result = await provider.select_live_expression([
                    {"role": "user", "text": "Joue-moi la variante B."},
                    {"role": "assistant", "text": "Regarde."},
                ])
                self.assertEqual(result, {"intent": label, "variant": None})

    async def test_invalid_or_late_annotation_is_not_retried(self):
        create = AsyncMock(return_value=completed("not-an-intent"))
        provider = ResponsesChat(SimpleNamespace(responses=SimpleNamespace(create=create)),
                                 SimpleNamespace(model="test", timeout_seconds=.02))
        context = [{"role": "assistant", "text": "Bonjour."}]
        with self.assertRaises(ValueError):
            await provider.select_live_expression(context)
        with self.assertRaises(ValueError):
            await provider.select_live_expression([{"role": "user", "text": "Quelque chose ?"}])
        create.assert_awaited_once()
        async def unresponsive(**_):
            await asyncio.Event().wait()
        create.side_effect = unresponsive
        with self.assertRaises(TimeoutError):
            await provider.select_live_expression(context)
        self.assertEqual(create.await_count, 2)
