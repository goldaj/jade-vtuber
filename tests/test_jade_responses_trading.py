import json
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

from src.jade_runtime.responses_chat import ResponsesChat
from src.jade_runtime.web_search import ToolActions


class TradingResponsesTests(unittest.IsolatedAsyncioTestCase):
    async def assert_read_follows_acknowledgement(self, *, operation, target, question, result, reply):
        reading = AsyncMock(return_value=result)
        tools = ToolActions(runtime_action=reading)
        intro = "[INTENT:neutral] Je vérifie."
        output = {
            "type": "function_call", "name": "jade_runtime_action", "call_id": "read-runtime",
            "arguments": json.dumps({"operation": operation, "target": target, "value": "", "offset": 0}),
        }

        async def first_round():
            yield {"type": "response.output_text.delta", "delta": intro}
            yield {"type": "response.completed",
                   "response": {"status": "completed", "output": [output], "output_text": intro}}

        create = AsyncMock(side_effect=[
            first_round(),
            {"status": "completed", "output": [],
             "output_text": f"[INTENT:neutral] {reply}"},
        ])
        client = SimpleNamespace(responses=SimpleNamespace(create=create))
        settings = SimpleNamespace(model="test", reasoning_effort="low", max_completion_tokens=300)
        chat = ResponsesChat(client, settings)
        messages = [{"role": "user", "content": question}]
        pieces = [piece async for piece in chat.complete_stream_with_tools(messages, tools)]
        self.assertEqual(pieces, [intro, " " + reply])
        reading.assert_awaited_once()
        self.assertEqual(json.loads(create.await_args.kwargs["input"][-1]["output"]), result)

    async def test_streamed_acknowledgement_does_not_replace_trading_answer(self):
        await self.assert_read_follows_acknowledgement(
            operation="trading_status", target="BTC", question="Quel est le PnL de BTC ?",
            result={"status": "ok", "trading": {"pnl_usd": "19473.82"}},
            reply="Son PnL est de 19473.82 USD.",
        )

    async def test_streamed_acknowledgement_does_not_replace_weather_answer(self):
        await self.assert_read_follows_acknowledgement(
            operation="weather_status", target="", question="Qu’est-ce qu’on voit par ta fenêtre ?",
            result={"status": "ok", "display": {"status": "rapporté", "condition": "snow"},
                    "weather": {"status": "ready", "condition": "cloud", "source": "open-meteo"}},
            reply="Mon décor montre de la neige. Open-Meteo annonce un ciel couvert.",
        )
