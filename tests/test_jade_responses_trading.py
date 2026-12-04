import json
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

from src.jade_runtime.responses_chat import ResponsesChat
from src.jade_runtime.web_search import ToolActions


class TradingResponsesTests(unittest.IsolatedAsyncioTestCase):
    async def test_streamed_acknowledgement_does_not_replace_trading_answer(self):
        amount = "19473.82"
        reading = AsyncMock(return_value={"status": "ok", "trading": {"pnl_usd": amount}})
        tools = ToolActions(runtime_action=reading)
        intro = "[INTENT:neutral] Je vérifie."
        output = {
            "type": "function_call", "name": "jade_runtime_action", "call_id": "read-trading",
            "arguments": json.dumps({"operation": "trading_status", "target": "BTC", "value": "", "offset": 0}),
        }

        async def first_round():
            yield {"type": "response.output_text.delta", "delta": intro}
            yield {"type": "response.completed",
                   "response": {"status": "completed", "output": [output], "output_text": intro}}

        create = AsyncMock(side_effect=[
            first_round(),
            {"status": "completed", "output": [],
             "output_text": f"[INTENT:neutral] Son PnL est de {amount} USD."},
        ])
        client = SimpleNamespace(responses=SimpleNamespace(create=create))
        settings = SimpleNamespace(model="test", reasoning_effort="low", max_completion_tokens=300)
        chat = ResponsesChat(client, settings)
        messages = [{"role": "user", "content": "Quel est le PnL de BTC ?"}]
        pieces = [piece async for piece in chat.complete_stream_with_tools(messages, tools)]
        self.assertEqual(pieces, [intro, f" Son PnL est de {amount} USD."])
        reading.assert_awaited_once()
        self.assertIn(amount, create.await_args.kwargs["input"][-1]["output"])
