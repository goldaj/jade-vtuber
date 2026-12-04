import json
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

from src.jade_runtime.responses_chat import ResponsesChat
from src.jade_runtime.web_search import ToolActions


AMOUNT = "19473.82"


def trading_call(*, another_tool=False):
    output = [{
        "type": "function_call", "name": "jade_runtime_action", "call_id": "read-trading",
        "arguments": json.dumps({"operation": "trading_status", "target": "", "value": "", "offset": 0}),
    }]
    if another_tool:
        output.append({
            "type": "function_call", "name": "jade_web_search", "call_id": "another-tool",
            "arguments": "{}",
        })
    return {"status": "completed", "output": output}


class PrivateTradingResponsesTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        async def read(_arguments, *, call_id=""):
            read.private_trading = True
            return {"status": "ok", "equity_usd": AMOUNT}

        self.web_search = AsyncMock()
        self.actions = ToolActions(web_action=self.web_search, runtime_action=read)
        self.messages = [{"role": "user", "content": "Quel est le solde de mon bot ?"}]
        self.create = AsyncMock()
        client = SimpleNamespace(responses=SimpleNamespace(create=self.create))
        settings = SimpleNamespace(model="test", reasoning_effort="low", max_completion_tokens=300)
        self.chat = ResponsesChat(client, settings)

    async def test_private_result_can_inform_only_a_tool_free_unlogged_answer(self):
        self.create.side_effect = [
            trading_call(another_tool=True),
            {"status": "completed", "output": [], "output_text": f"Le solde est de {AMOUNT} USD.",
             "usage": {"input_tokens": 154, "output_tokens": 21}},
        ]
        with patch("src.jade_runtime.responses_chat.event") as log, patch(
                "src.jade_runtime.responses_chat.record_model_usage") as usage:
            answer = await self.chat.complete_with_tools(self.messages, self.actions)
        self.assertIn(AMOUNT, answer)
        self.assertEqual(self.create.await_count, 2)
        request = self.create.await_args.kwargs
        self.assertNotIn("tools", request)
        self.assertFalse(request["store"])
        self.assertIn(AMOUNT, request["input"][-2]["output"])
        self.assertEqual(json.loads(request["input"][-1]["output"])["reason"], "private_trading_read")
        self.web_search.assert_not_called()
        self.assertNotIn(AMOUNT, str(log.call_args_list))
        usage.assert_called_with(154, 21)

    async def test_private_provider_error_cannot_echo_the_account_value(self):
        private_errors = [
            RuntimeError(f"request echoed {AMOUNT}"),
            {"status": "failed", "error": {"message": f"response echoed {AMOUNT}"}},
        ]
        for error in private_errors:
            with self.subTest(error=type(error)):
                self.actions.runtime_action.private_trading = False
                self.create.side_effect = [trading_call(), error]
                with patch("src.jade_runtime.responses_chat.event") as log, self.assertRaises(RuntimeError) as failure:
                    await self.chat.complete_with_tools(self.messages, self.actions)
                self.assertNotIn(AMOUNT, str(failure.exception))
                self.assertNotIn(AMOUNT, str(log.call_args_list))
