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
        with patch.object(reader, "_fetch", return_value=json.dumps(source).encode()) as fetch:
            report = await reader.read()
        fetch.assert_awaited_once()
        self.assertEqual(report.observation_age, "17 min 00 s")
        self.assertIn("123,45", report.text)
        self.assertIn("BTC long", report.text)
        self.assertIn("stop ", report.text)
        self.assertNotIn("périmé", report.text)
        self.assertNotIn("sentinel", report.text)

    def test_only_a_private_dashboard_origin_can_be_configured(self):
        for origin in ("https://example.com:8443", "http://dashboard.example.ts.net:8443",
                       "https://dashboard.example.ts.net:8443/api/other",
                       "https://alice@dashboard.example.ts.net:8443"):
            with self.subTest(origin=origin):
                with self.assertRaises(TradingStatusUnavailable):
                    TradingStatusReader(origin)
