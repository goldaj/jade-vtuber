from decimal import Decimal
import json
import unittest

from src.jade_runtime.trading_details import trading_details


class TradingDetailsTests(unittest.TestCase):
    def test_account_pnl_uses_the_dashboard_total_and_valuation(self):
        observed_at = "2026-12-04T07:15:06+00:00"
        valuation_at = "2026-12-04T08:20:00+01:00"
        overview = {"equity_usd": 123.45, "observed_at": observed_at,
                    "observed_realized_net_usd": "4.50", "net_pnl_usd": None}
        pocket = {"mode": True, "valuation_at": valuation_at, "valuation_equity_usdc": "124.00",
                  "valuation_fresh": False, "display_net_pnl_usdc": "-9.12345600", "net_pnl_usdc": "-8.50"}
        account = trading_details({**overview, "pocket_control": pocket})["account"]
        self.assertEqual(account["total_net_pnl"], {
            "amount": "-9.12345600", "currency": "USDC", "observed_at": valuation_at,
            "scope": "all_pockets_excluding_deposits_and_withdrawals",
        })
        self.assertEqual(account["observed_realized_net_usd"], "4.50")
        for update in ({"display_net_pnl_usdc": None}, {"unexplained_movement": True},
                       {"valuation_equity_usdc": None}):
            with self.subTest(update=update):
                result = trading_details({**overview, "pocket_control": {**pocket, **update}})
                self.assertIsNone(result["account"]["total_net_pnl"]["amount"])

    def test_older_pocket_and_legacy_account_pnl(self):
        observed_at = "2026-12-04T07:15:06+00:00"
        overview = {"observed_at": observed_at, "equity_usd": 123.45, "net_pnl_usd": "23.4500"}
        pocket = {"mode": True, "valuation_at": "2026-12-04T08:15:06+01:00", "net_pnl_usdc": "0"}
        result = trading_details({**overview, "pocket_control": pocket})["account"]["total_net_pnl"]
        self.assertEqual(result["amount"], "0")
        self.assertEqual(result["currency"], "USDC")
        legacy = trading_details(overview)["account"]["total_net_pnl"]
        self.assertEqual(legacy, {"amount": "23.4500", "currency": "USD", "observed_at": observed_at})

    def test_owner_projection_includes_dated_per_asset_evidence(self):
        stamp = "2026-12-04T07:15:06+00:00"
        timestamp = 1_796_368_506_000
        payload = {
            "network": "mainnet", "service_up": True, "execution_mode": "MULTI_ASSET_LIVE",
            "observed_at": stamp, "observation_age_ms": 1_020_000, "data_fresh": False,
            "active_strategy": "pilot-ema50-200-v1", "signatures_enabled": False,
            "equity_usd": Decimal("309.000001"), "observed_realized_net_usd": None,
            "economics_scope": "OBSERVED_WINDOW_ONLY", "availability": {"open_positions": False},
            "entries": {"available": True, "entries_enabled": False, "csrf_token": "private-sentinel"},
            "open_positions": [{
                "coin": "xyz:NVDA", "side": "LONG", "size": "0.001234567890001",
                "entry_price": Decimal("170.001"), "stop_price_usd": Decimal("167.50"),
                "unrealized_pnl_usd": "1.2300001", "strategy": "sweep-mom180-lc-h4-v1",
                "native_stop_required": True, "protection_confirmed": True,
                "order_id": "private-sentinel", "wallet": "private-sentinel",
            }],
            "closed_positions": [{"coin": "xyz:NVDA", "closed_at": stamp, "side": "SHORT",
                                  "net_pnl_usd": Decimal("-0.0123456001")}],
            "asset_economics": {
                "xyz:NVDA": {"fees_usd": "0.00981", "funding_usd": None, "realized_gross_usd": "1.3",
                             "realized_net_usd": None, "funding_history_ambiguous": True,
                             "observed_from_ms": timestamp},
            },
            "asset_signals": {"xyz:NVDA": {"coin": "xyz:NVDA", "time_ms": timestamp, "target_side": 1,
                                          "reason": "TREND_ENTRY_LONG", "strategy": "sweep-mom180-lc-h4-v1"}},
            "pocket_checks": {"xyz:NVDA": [{"coin": "xyz:NVDA", "time": stamp, "action": "PROTECTED",
                                           "reason": "NATIVE_STOP_OBSERVED"}]},
            "pocket_control": {
                "valuation_at": stamp, "pending_usdc": "10", "csrf_token": "private-sentinel",
                "pending_deposits": [{"time_ms": timestamp, "original_usdc": "20", "remaining_usdc": "10",
                                      "id": "private-sentinel"}],
                "assets": [{"coin": "xyz:NVDA", "capital_usdc": Decimal("100.01"),
                            "strategy": "sweep-mom180-lc-h4-v1", "net_pnl_usdc": "0.010", "funded": True}],
                "strategy_options": [{"id": "sweep-mom180-lc-h4-v1", "label": "private-sentinel",
                                      "frame": "H4", "native_stop": True, "selectable": True}],
            },
            "portfolio_control": {
                "live_multi_asset_enabled": True, "revision": "private-sentinel",
                "assets": [{"coin": "BTC", "enabled": False, "max_notional_usd": "50"},
                           {"coin": "xyz:NVDA", "enabled": True, "max_notional_usd": "100"}],
            },
        }

        report = trading_details(payload, pocket_revision={
            "refresh_result": {"status": "done", "requested_ms": timestamp, "request_id": "private-sentinel"},
        })

        self.assertEqual(report["service"]["observation_age_ms"], 1_020_000)
        self.assertIs(report["service"]["service_up"], True)
        self.assertIs(report["service"]["entries_enabled"], False)
        self.assertEqual(report["account"]["equity_usd"], "309.000001")
        self.assertIsNone(report["account"]["observed_realized_net_usd"])
        self.assertEqual(report["closed_positions"][0]["net_pnl_usd"], "-0.0123456001")
        nvidia = report["assets"]["xyz:NVDA"]
        self.assertEqual(nvidia["name"], "NVIDIA")
        self.assertIs(nvidia["position_open"], True)
        self.assertEqual(nvidia["position"]["size"], "0.001234567890001")
        self.assertEqual(nvidia["position"]["stop_price_usd"], "167.50")
        self.assertIsNone(nvidia["position"]["mark_price_usd"])
        self.assertEqual(nvidia["economics"]["fees_usd"], "0.00981")
        self.assertIsNone(nvidia["economics"]["funding_usd"])
        self.assertEqual(nvidia["pocket"]["strategy"], "sweep-mom180-lc-h4-v1")
        self.assertEqual(nvidia["portfolio_configuration"]["max_notional_usd"], "100")
        self.assertEqual(nvidia["signal"]["target_side"], 1)
        self.assertEqual(nvidia["checks"][0]["reason"], "NATIVE_STOP_OBSERVED")
        self.assertIs(report["assets"]["BTC"]["position_open"], False)
        self.assertEqual(report["strategies"]["options"][0]["label"], "Momentum 180 bougies long/cash, H4")
        self.assertEqual(report["pockets"]["refresh"]["status"], "done")
        self.assertNotIn("private-sentinel", json.dumps(report))

    def test_missing_and_untrusted_fields_stay_unknown(self):
        payload = {
            "service_up": False, "equity_usd": float("inf"), "free_usdc": False,
            "gross_exposure_usd": "0E-999", "observed_at": "2026-02-31T12:15:06Z",
            "asset_signals": {"BTC": {"reason": "unexpected text", "target_side": True}},
            "open_positions": [{"coin": "ETH", "side": "private-sentinel"}],
            "strategy_control": {"requested_strategy": "private-sentinel"},
            "protection_alerts": [{"coin": "BTC", "state": ["private-sentinel"]}],
        }
        report = trading_details(payload)
        self.assertEqual(report["service"]["service_up"], False)
        self.assertIsNone(report["service"]["observed_at"])
        self.assertIsNone(report["account"]["equity_usd"])
        self.assertIsNone(report["account"]["free_usdc"])
        self.assertIsNone(report["account"]["gross_exposure_usd"])
        self.assertIsNone(report["assets"]["BTC"]["position_open"])
        self.assertIsNone(report["assets"]["BTC"]["signal"]["target_side"])
        self.assertIsNone(report["assets"]["BTC"]["signal"]["reason"])
        self.assertIsNone(report["strategies"]["requested"])
        self.assertIsNone(report["closed_positions"])
        self.assertEqual(report["protection_alerts"], [])
