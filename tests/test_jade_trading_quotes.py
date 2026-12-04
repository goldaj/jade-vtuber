import json
import unittest
from unittest.mock import patch

import httpx2 as httpx

from src.jade_runtime import trading_quotes


class TradingQuotesTests(unittest.IsolatedAsyncioTestCase):
    async def test_exact_contract_mid_and_partial_unavailability(self):
        requests = []

        def respond(request):
            self.assertEqual(request.method, "POST")
            self.assertEqual(str(request.url), "https://api.hyperliquid.xyz/info")
            body = json.loads(request.content)
            self.assertEqual(set(body), {"type", "dex"})
            self.assertEqual(body["type"], "metaAndAssetCtxs")
            requests.append(body["dex"])
            if body["dex"] == "":
                payload = [
                    {"universe": [{"name": "BTC"}, {"name": "ZEC"}, {"name": "ETH"}]},
                    [{"midPx": "99000.123400"}, {"midPx": None, "markPx": "55.2"}, {"midPx": "1700"}],
                ]
                return httpx.Response(200, stream=httpx.ByteStream(json.dumps(payload).encode()))
            if body["dex"] == "xyz":
                payload = [{"universe": [{"name": "xyz:NVDA"}]}, [{"midPx": "177.25"}]]
                return httpx.Response(200, stream=httpx.ByteStream(json.dumps(payload).encode()))
            return httpx.Response(503)

        client = httpx.AsyncClient(transport=httpx.MockTransport(respond))
        with patch.object(trading_quotes.httpx, "AsyncClient", return_value=client):
            prices = await trading_quotes.read_market_quotes(
                ["BTC", "ZEC", "xyz:NVDA", "other:TEST", "not a contract"],
            )
        self.assertCountEqual(requests, ["", "xyz", "other"])
        self.assertEqual(prices, {"BTC": "99000.123400", "xyz:NVDA": "177.25"})

    def test_inconsistent_rows_do_not_reassociate_prices(self):
        payload = [{"universe": [{"name": "BTC"}, {"name": "ETH"}]}, [{"midPx": "123"}]]
        self.assertEqual(trading_quotes._mid_prices(payload, {"BTC", "ETH"}), {})
