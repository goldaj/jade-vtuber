import asyncio
from contextlib import closing
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from src.jade_runtime.global_spend import (
    ECB_URL, OPENAI_COSTS_URL, TAVILY_USAGE_URL, GlobalSpendCollector, paris_month,
)


class GlobalSpendTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "spend.sqlite3"
        self.now = datetime(2026, 11, 27, 12, tzinfo=timezone.utc)
        self.calls = []
        self.costs = [{"amount": {"value": 20, "currency": "usd"}}]
        self.account = {"current_plan": "Researcher", "plan_usage": 100, "paygo_usage": 0,
                        "plan_limit": 1000, "paygo_limit": 0}
        self.errors = set()

    def tearDown(self):
        self.temp.cleanup()

    def get(self, url, key=""):
        self.calls.append((url, key))
        if any(url.startswith(value) for value in self.errors):
            raise OSError("private body must never appear")
        if url.startswith(OPENAI_COSTS_URL):
            query = parse_qs(urlsplit(url).query)
            payload = {"data": [{"start_time": int(query["start_time"][0]),
                                 "end_time": int(query["end_time"][0]), "results": self.costs}],
                       "has_more": False, "next_page": None}
            return json.dumps(payload).encode()
        if url == TAVILY_USAGE_URL:
            # KEY usage intentionally differs: the global total must use account.
            return json.dumps({"key": {"usage": 1}, "account": self.account}).encode()
        if url == ECB_URL:
            return ('<Envelope><Cube><Cube time="' + self.now.date().isoformat() +
                    '"><Cube currency="USD" rate="2"/></Cube></Cube></Envelope>').encode()
        raise AssertionError("unexpected endpoint")

    def collector(self, **kwargs):
        return GlobalSpendCollector(admin_key="offline-admin", tavily_key="offline-tavily", web_enabled=True,
                                    db_path=self.path, now=lambda: self.now, get=self.get, **kwargs)

    async def test_all_openai_products_no_filters_and_account_tavily_are_converted(self):
        collector = self.collector()
        result = await collector.collect()
        self.assertEqual(result["coverage"], "bounded")
        self.assertEqual(result["month"], "2026-11")
        # OpenAI20 + Tavily100 consumed credits *0.008, / USD-per-EUR2.
        self.assertEqual(Decimal(result["spent_eur"]), Decimal("10.4"))
        self.assertEqual(result["sources"]["tavily"]["reported_credits"], "100")
        self.assertNotIn("month_boundary_upper_usd", result["sources"]["tavily"])
        self.assertFalse(result["final_invoice_guaranteed"])
        self.assertIsNone(result["sources"]["openai"]["complete_through"])
        cost_url = next(url for url, _ in self.calls if url.startswith(OPENAI_COSTS_URL))
        query = parse_qs(urlsplit(cost_url).query)
        self.assertEqual(set(query), {"start_time", "end_time", "bucket_width", "limit"})
        self.assertEqual(int(query["start_time"][0]), int(datetime(2026, 10, 31, 23, tzinfo=timezone.utc).timestamp()))
        self.assertNotIn("offline-admin", str(result))
        self.assertNotIn("offline-tavily", str(result))

    async def test_missing_admin_is_unknown_not_zero_even_if_other_provider_works(self):
        collector = GlobalSpendCollector(db_path=self.path, now=lambda: self.now, get=self.get)
        result = await collector.collect()
        self.assertEqual(result["coverage"], "unknown")
        self.assertEqual(result["reason"], "openai_admin_key_missing")
        self.assertIsNone(result["spent_eur"])
        self.assertFalse(any(url.startswith(OPENAI_COSTS_URL) for url, _ in self.calls))

    async def test_no_tavily_when_never_configured(self):
        collector = GlobalSpendCollector(admin_key="offline", db_path=self.path, now=lambda: self.now, get=self.get)
        result = await collector.collect()
        self.assertEqual(result["sources"]["tavily"]["status"], "not_applicable")
        self.assertEqual(Decimal(result["spent_eur"]), Decimal(10))
        self.assertFalse(any(url == TAVILY_USAGE_URL for url, _ in self.calls))

    async def test_disabling_tavily_midmonth_cannot_erase_existing_spend(self):
        await self.collector().collect()
        disabled = GlobalSpendCollector(admin_key="offline", db_path=self.path, now=lambda: self.now, get=self.get)
        result = await disabled.collect()
        self.assertEqual(result["reason"], "tavily_key_missing")
        self.assertEqual(result["coverage"], "unknown")
        self.assertEqual(Decimal(result["last_known_eur"]), Decimal("10.4"))

    def test_slow_monthly_report_shares_one_budget_across_pages(self):
        collector = GlobalSpendCollector(admin_key="offline", db_path=self.path)
        with patch("src.jade_runtime.global_spend.monotonic_time") as clock, \
             patch("src.jade_runtime.global_spend.build_opener") as opener:
            read = opener.return_value.open.return_value.__enter__.return_value.read
            read.side_effect = [b'{"data":[],"has_more":true,"next_page":"page2"}',
                                b'{"data":[],"has_more":false}']
            clock.monotonic.side_effect = [0, 0, 11, 11, 14, 14]
            self.assertEqual(collector._openai(self.now)["status"], "ok")
            self.assertEqual([call.kwargs["timeout"] for call in opener.return_value.open.call_args_list],
                             [14, 7])
            clock.monotonic.side_effect = [0, 0, 19]
            read.side_effect = [b'{"data":[],"has_more":false}']
            with self.assertRaises(TimeoutError):
                collector._openai(self.now)

    def test_interrupted_costs_page_uses_only_remaining_time_and_is_counted_once(self):
        collector = GlobalSpendCollector(admin_key="offline", db_path=self.path)
        start = int(self.now.timestamp()) - 86400
        page = {"start_time": start, "end_time": start + 3600,
                "results": [{"amount": {"currency": "usd", "value": "3"}}]}
        first = json.dumps({"data": [page], "has_more": True, "next_page": "p2"}).encode()
        final = json.dumps({"data": [{**page, "start_time": start + 3600, "end_time": start + 7200}],
                            "has_more": False}).encode()
        with patch("src.jade_runtime.global_spend.monotonic_time") as clock, \
                patch.object(collector, "_cost_page", side_effect=[first, TimeoutError, final]) as fetch:
            clock.monotonic.side_effect = [0, 0, 1, 1, 15, 17, 17]
            result = collector._openai(self.now)
            self.assertEqual(result["amounts"]["USD"], "6")
            self.assertEqual(fetch.call_args_list[1].args, fetch.call_args_list[2].args)
            self.assertEqual([x.kwargs["timeout"] for x in fetch.call_args_list], [14, 14, 3])

    def test_no_retry_after_refusal_timeout_budget_or_second_interruption(self):
        from urllib.error import HTTPError, URLError
        collector = GlobalSpendCollector(admin_key="offline", db_path=self.path)
        for error, elapsed, calls in ((HTTPError("https://example.invalid", 429, "", None, None), 1, 1),
                                       (TimeoutError(), 17.5, 1), (URLError(TimeoutError()), 14, 2)):
            with patch("src.jade_runtime.global_spend.monotonic_time") as clock, \
                    patch.object(collector, "_cost_page", side_effect=error) as fetch:
                clock.monotonic.side_effect = [0, 0, elapsed]
                with self.assertRaises((TimeoutError, URLError)):
                    collector._openai(self.now)
                self.assertEqual(fetch.call_count, calls)

    async def test_provider_failure_keeps_previous_total_but_is_not_permission(self):
        collector = self.collector()
        previous = await collector.collect()
        self.errors.add(OPENAI_COSTS_URL)
        result = await collector.collect()
        self.assertEqual(result["coverage"], "unknown")
        self.assertIsNone(result["spent_eur"])
        self.assertEqual(result["last_known_eur"], previous["spent_eur"])
        self.assertNotIn("private body", str(result))

    async def test_cost_lookup_errors_are_distinct_from_thresholds_and_generation_failures(self):
        from urllib.error import HTTPError
        collector = self.collector()

        def refused(now):
            raise HTTPError("https://example.invalid", 429, "private details", None, None)

        result = await collector._source("openai", refused, self.now)
        self.assertEqual(result, {"status": "unknown", "reason": "openai_rate_limited"})

    async def test_fx_failure_and_unknown_currency_are_not_zero(self):
        self.errors.add(ECB_URL)
        result = await self.collector().collect()
        self.assertEqual(result["coverage"], "unknown")
        self.assertIn("fx_unavailable", result["issues"])
        self.errors.clear()
        self.costs[0]["amount"]["currency"] = "XYZ"
        result = await self.collector().collect()
        self.assertEqual(result["reason"], "fx_currency_unavailable")
        self.assertIsNone(result["spent_eur"])

    async def test_custom_pricing_is_unknown_and_unused_quota_is_never_spend(self):
        self.account["current_plan"] = "Enterprise"
        result = await self.collector().collect()
        self.assertEqual(result["reason"], "tavily_custom_or_unknown_pricing")
        self.account["current_plan"] = "Researcher"
        self.account["plan_limit"] = 10000
        self.account["paygo_limit"] = None
        result = await self.collector().collect()
        self.assertEqual(result["coverage"], "bounded")
        self.assertEqual(result["sources"]["tavily"]["reported_credits"], "100")
        self.assertEqual(Decimal(result["spent_eur"]), Decimal("10.4"))

    async def test_first_observation_during_ambiguous_month_boundary_waits_for_cycle(self):
        self.now = datetime(2026, 11, 30, 23, 30, tzinfo=timezone.utc)
        collector = self.collector()
        result = await collector.collect()
        self.assertEqual(result["reason"], "tavily_cycle_boundary_unknown")
        self.assertIsNone(result["spent_eur"])
        self.account["plan_usage"] = 1
        self.now += timedelta(hours=2)
        result = await collector.collect()
        self.assertEqual(result["coverage"], "bounded")
        self.assertEqual(result["sources"]["tavily"]["cycle_evidence"]["basis"], "observed_reset")

    async def test_cycle_becomes_identifiable_after_boundary_without_inventing_quota_cost(self):
        self.now = datetime(2026, 11, 30, 23, 30, tzinfo=timezone.utc)
        collector = self.collector()
        self.assertEqual((await collector.collect())["coverage"], "unknown")
        self.now += timedelta(hours=49)
        result = await collector.collect()
        self.assertEqual(result["coverage"], "bounded")
        self.assertEqual(Decimal(result["spent_eur"]), Decimal("10.4"))

    async def test_unexpected_tavily_counter_reset_is_visible(self):
        collector = self.collector()
        await collector.collect()
        self.account["plan_usage"] = 0
        result = await collector.collect()
        self.assertEqual(result["reason"], "tavily_cycle_decreased_unexpectedly")
        self.assertEqual(result["coverage"], "unknown")

    async def test_repeated_cumulative_reports_do_not_add_again_and_fx_is_cached(self):
        collector = self.collector()
        first = await collector.collect()
        second = await collector.collect()
        self.assertEqual(first["spent_eur"], second["spent_eur"])
        self.assertEqual(sum(url == ECB_URL for url, _ in self.calls), 1)

    async def test_old_month_failure_never_supplies_a_new_month_zero_or_total(self):
        collector = self.collector()
        await collector.collect()
        self.now = datetime(2026, 11, 30, 23, tzinfo=timezone.utc)
        self.errors.add(OPENAI_COSTS_URL)
        result = await collector.collect()
        self.assertEqual(result["month"], "2026-12")
        self.assertNotIn("last_known_eur", result)

    async def test_cancelled_collection_joins_source_worker_before_private_file_cleanup(self):
        collector = self.collector()
        entered, finished = asyncio.Event(), asyncio.Event()
        release = threading.Event()
        loop = asyncio.get_running_loop()
        original = collector._tavily

        def slow_source(now):
            try:
                with closing(collector.store.connect()) as db:
                    db.execute("SELECT value FROM global_spend_state LIMIT 1").fetchone()
                    loop.call_soon_threadsafe(entered.set)
                    if not release.wait(2):
                        raise AssertionError("test did not release collector worker")
                return original(now)
            finally:
                loop.call_soon_threadsafe(finished.set)

        collector._tavily = slow_source
        task = asyncio.create_task(collector.collect())
        await asyncio.wait_for(entered.wait(), 1)
        try:
            task.cancel()
            await asyncio.sleep(.01)
            task.cancel()  # A second stop request cannot detach the real worker.
            await asyncio.sleep(.01)
            self.assertFalse(task.done(), "collection cancellation abandoned its SQLite-owning worker")
        finally:
            release.set()
            await asyncio.gather(task, return_exceptions=True)
            await asyncio.wait_for(finished.wait(), 1)

    def test_month_boundaries_paris_not_utc_in_winter_summer_and_dst(self):
        for instant, month, start in (
            (datetime(2026, 11, 30, 23, tzinfo=timezone.utc), "2026-12", datetime(2026, 11, 30, 23, tzinfo=timezone.utc)),
            (datetime(2026, 6, 30, 22, tzinfo=timezone.utc), "2026-07", datetime(2026, 6, 30, 22, tzinfo=timezone.utc)),
            (datetime(2026, 3, 31, 22, tzinfo=timezone.utc), "2026-04", datetime(2026, 3, 31, 22, tzinfo=timezone.utc)),
        ):
            with self.subTest(month=month):
                actual, lo, hi = paris_month(instant)
                self.assertEqual((actual, lo), (month, start))
                self.assertGreater(hi, lo)


if __name__ == "__main__":
    unittest.main()
