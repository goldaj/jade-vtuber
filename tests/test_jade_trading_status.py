import json
import unittest
from unittest.mock import patch

from src.jade_runtime.trading_status import TradingStatusReader, TradingStatusUnavailable


class TradingStatusTests(unittest.IsolatedAsyncioTestCase):
    async def test_old_observation_is_dated_and_operator_fields_are_excluded(self):
        source = {
            "version": 1, "network": "mainnet", "service_up": True,
            "observation_age_ms": 1_020_000, "observed_at": "2026-12-04T07:15:06+00:00",
            "data_fresh": False, "equity_usd": 123.45,
            "open_positions": [{"coin": "BTC", "side": "LONG", "stop_price_usd": 71000}],
            "availability": {"equity_usd": False, "open_positions": False},
            "pocket_control": {"csrf_token": "private-csrf-sentinel",
                               "pending_deposits": [{"id": "private-id-sentinel"}]},
        }
        reader = TradingStatusReader("https://dashboard.example.ts.net:8443")
        with (patch.object(reader, "_fetch", return_value=json.dumps(source).encode()) as fetch,
              patch.object(reader, "_pocket_revision", return_value=None),
              patch("src.jade_runtime.trading_status.read_market_quotes", return_value={"BTC": "72001.123456"})):
            report = await reader.read()
        fetch.assert_awaited_once()
        self.assertEqual(report.observation_age, "17 min 00 s")
        self.assertNotIn("sentinel", str(report.details))
        self.assertEqual(report.details["account"]["equity_usd"], "123.45")
        asset = report.details["assets"]["BTC"]
        self.assertTrue(asset["position_open"])
        self.assertEqual(asset["position"]["stop_price_usd"], "71000")
        self.assertEqual(asset["public_mid_price_usd"], "72001.123456")
        btc_view = report.for_asset("btc")
        self.assertEqual(set(btc_view["assets"]), {"BTC"})
        self.assertEqual(btc_view["account"], report.for_asset("account")["account"])
        self.assertNotIn("assets", report.for_asset("account"))

    def test_only_a_private_dashboard_origin_can_be_configured(self):
        for origin in ("https://example.com:8443", "http://dashboard.example.ts.net:8443",
                       "https://dashboard.example.ts.net:8443/api/other",
                       "https://alice@dashboard.example.ts.net:8443"):
            with self.subTest(origin=origin):
                with self.assertRaises(TradingStatusUnavailable):
                    TradingStatusReader(origin)
