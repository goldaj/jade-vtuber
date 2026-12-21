"""Offline forecast and geocoding tests for the mobile salon."""
import asyncio
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import Mock

from src.jade_runtime.world_weather import WorldWeather


def request_at(latitude=45.76403, longitude=4.83566):
    return {"action": "weather", "latitude": latitude, "longitude": longitude}


def report_at(now, **overrides):
    return {
        "action": "report", "instance": "sender_mobile_one", "sequence": 1, "visible": True,
        "room": "bedroom", "phase": "night", "season": "winter", "condition": "snow",
        "observed_at": now - 60, "expires_at": now + 60,
        "latitude": 45.764, "longitude": 4.8357, "label": "Lyon, France", **overrides,
    }


class WorldWeatherTests(unittest.IsolatedAsyncioTestCase):
    @unittest.skipUnless(shutil.which("node"), "Node is required for the mobile salon")
    def test_mobile_ambience_toggle(self):
        script = Path(__file__).with_name("mobile_room_world_test.js")
        result = subprocess.run(["node", str(script)], capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, (result.stdout + result.stderr).decode("utf-8", "replace"))

    async def test_manual_search_labels_locations_and_keeps_timezone(self):
        fetch = Mock(return_value={"results": [
            {"name": "Lyon", "admin2": "Rhône", "admin1": "Auvergne-Rhône-Alpes",
             "country": "France", "latitude": 45.76403, "longitude": 4.83566,
             "timezone": "Europe/Paris"},
            {"name": "Lyon", "admin1": "Colorado", "country": "États-Unis",
             "latitude": 40.2247, "longitude": -105.2714},
            {"name": "Invalid", "latitude": False, "longitude": 4.8},
        ]})
        weather = WorldWeather(fetch=fetch)
        fetch.assert_not_called()
        result = await weather.request({"action": "search", "query": " Lyon "})
        self.assertEqual(result, {"status": "ready", "places": [
            {"label": "Lyon, Rhône, Auvergne-Rhône-Alpes, France",
             "latitude": 45.764, "longitude": 4.8357, "time_zone": "Europe/Paris"},
            {"label": "Lyon, Colorado, États-Unis",
             "latitude": 40.2247, "longitude": -105.2714, "time_zone": None},
        ]})
        fetch.assert_called_once_with("https://geocoding-api.open-meteo.com/v1/search",
                                      {"name": "Lyon", "count": 5, "language": "fr"})

    async def test_weather_reuses_quantized_location_until_expiry_and_discards_old_result(self):
        now = 1_800_000_000
        fetch = Mock(side_effect=[
            {"current": {"time": now - 1000, "weather_code": 63, "temperature_2m": 10.1}},
            OSError("network down"),
            {"current": {"time": now + 920, "weather_code": 71}},
        ])
        weather = WorldWeather(clock=lambda: now, fetch=fetch)
        first, second = await asyncio.gather(
            weather.request(request_at()), weather.request(request_at(45.76404, 4.83567)),
        )
        self.assertEqual(first, second)
        self.assertEqual(first, {"status": "ready", "condition": "rain", "observed_at": now - 1000,
                                 "expires_at": now + 800, "source": "open-meteo", "temperature_c": 10.1})
        fetch.assert_called_once_with("https://api.open-meteo.com/v1/forecast", {
            "latitude": 45.764, "longitude": 4.8357, "current": "weather_code,temperature_2m",
            "timeformat": "unixtime", "timezone": "GMT", "forecast_days": 1,
        })
        now += 800
        expired = await weather.request(request_at())
        self.assertEqual(expired, {"status": "unavailable", "condition": "unknown", "observed_at": None,
                                   "expires_at": None, "source": "open-meteo", "temperature_c": None})
        self.assertEqual(await weather.request(request_at()), expired)
        self.assertEqual(fetch.call_count, 2)
        now += 120
        self.assertEqual((await weather.request(request_at()))["condition"], "snow")
        self.assertEqual(fetch.call_count, 3)

    async def test_invalid_queries_and_coordinates_are_rejected_before_fetching(self):
        fetch = Mock()
        weather = WorldWeather(fetch=fetch)
        for payload in (None, {}, {"action": "search", "query": "A"},
                        {"action": "search", "query": "AB\nCD"}, request_at(True),
                        request_at(float("inf")), request_at(91), request_at(longitude=-181),
                        {**request_at(), "url": "https://example.test/"}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                await weather.request(payload)
        fetch.assert_not_called()

    async def test_unknown_conditions_and_timestamps_never_look_like_clear_weather(self):
        now = 1_800_000_000
        for code, observed_at in ((100, now), (True, now), (0, now + 1), (0, now - 1800), (0, str(now))):
            with self.subTest(code=code, observed_at=observed_at):
                fetch = Mock(return_value={"current": {"time": observed_at, "weather_code": code}})
                weather = WorldWeather(clock=lambda: now, fetch=fetch)
                self.assertEqual((await weather.request(request_at()))["condition"], "unknown")

    async def test_dressing_reports_no_window_but_keeps_access_to_outside_weather(self):
        now = 1_800_000_000
        fetch = Mock(return_value={"current": {"time": now - 20, "weather_code": 63}})
        service = WorldWeather(clock=lambda: now, fetch=fetch)
        with self.assertRaises(ValueError):
            await service.request(report_at(now, room="dressing"))
        await service.request(report_at(now, room="dressing", phase=None, season=None,
                                        condition=None, observed_at=None, expires_at=None))
        result = await service.consult()
        self.assertEqual(result["display"]["room"], "dressing")
        self.assertEqual(result["display"]["mode"], "original")
        self.assertIsNone(result["display"]["condition"])
        self.assertEqual(result["weather"]["condition"], "rain")

    async def test_report_and_real_weather_stay_distinct_and_expire(self):
        now = 1_800_000_000
        fetch = Mock(return_value={"current": {"time": now - 20, "weather_code": 63}})
        service = WorldWeather(clock=lambda: now, fetch=fetch)
        self.assertEqual((await service.consult())["weather"]["status"], "location_unknown")
        fetch.assert_not_called()

        report = report_at(now)
        self.assertEqual(await service.request(report), {"status": "accepted"})
        self.assertEqual(await service.request({**report, "room": "kitchen"}), {"status": "ignored"})
        fetch.assert_not_called()

        result = await service.consult()
        self.assertEqual(result["display"], {"status": "rapporté", "mode": "synchronise", "room": "bedroom",
                                             "phase": "night", "season": "winter", "condition": "snow",
                                             "observed_at": now - 60, "expires_at": now + 60, "age_seconds": 0})
        self.assertEqual(result["weather"]["condition"], "rain")
        self.assertEqual(result["weather"]["age_seconds"], 20)
        self.assertEqual(result["weather"]["label"], "Lyon, France")
        self.assertNotIn("instance", str(result))
        self.assertNotIn("latitude", str(result))

        now += 60
        self.assertEqual((await service.consult())["display"], {"status": "inconnu"})
        original = {"phase": None, "season": None, "condition": None, "observed_at": None, "expires_at": None}
        self.assertEqual(await service.request(report_at(now, sequence=2, **original)), {"status": "accepted"})
        self.assertEqual((await service.consult())["display"]["mode"], "original")
        await service.request(report_at(now, sequence=3, visible=False, **original))
        hidden = await service.consult()
        self.assertEqual(hidden["display"], {"status": "inconnu"})
        self.assertEqual(hidden["weather"]["condition"], "rain")
        fetch.assert_called_once()

        now += 300
        self.assertEqual((await service.consult())["weather"]["status"], "location_unknown")
        fetch.assert_called_once()

    async def test_divergent_visible_scenes_do_not_choose_a_location(self):
        now = 1_800_000_000
        fetch = Mock()
        service = WorldWeather(clock=lambda: now, fetch=fetch)
        await service.request(report_at(now))
        await service.request(report_at(now, instance="sender_mobile_two", room="kitchen",
                                        latitude=48.86, longitude=2.35, label="Paris, France"))

        result = await service.consult()
        self.assertEqual(result["display"], {"status": "ambigu"})
        self.assertEqual(result["weather"]["status"], "ambiguous")
        fetch.assert_not_called()

    async def test_consultation_of_named_city_resolves_or_reports_ambiguity(self):
        now = 1_800_000_000
        fetch = Mock(side_effect=[
            {"results": [
                {"name": "Paris", "country": "France", "latitude": 48.86, "longitude": 2.35},
                {"name": "Paris", "country": "États-Unis", "latitude": 33.66, "longitude": -95.56},
            ]},
            {"results": [
                {"name": "Paris", "country": "France", "latitude": 48.86, "longitude": 2.35},
                {"name": "Parisot", "country": "France", "latitude": 44.26, "longitude": 1.86},
            ]},
            {"current": {"time": now - 30, "weather_code": 97, "temperature_2m": -2.4}},
        ])
        service = WorldWeather(clock=lambda: now, fetch=fetch)
        ambiguous = (await service.consult("Paris"))["weather"]
        self.assertEqual(ambiguous["status"], "ambiguous")
        self.assertEqual(ambiguous["candidates"], ["Paris, France", "Paris, États-Unis"])
        self.assertEqual(fetch.call_count, 1)
        result = await service.consult("Paris, France")
        self.assertEqual(result["display"], {"status": "inconnu"})
        self.assertEqual(result["weather"]["label"], "Paris, France")
        self.assertEqual(result["weather"]["condition"], "storm")
        self.assertEqual(result["weather"]["temperature_c"], -2.4)
        self.assertEqual(fetch.call_count, 3)
