"""Offline forecast and geocoding tests for the mobile salon."""
import asyncio
import unittest
from unittest.mock import Mock

from src.jade_runtime.world_weather import WorldWeather


def request_at(latitude=45.76403, longitude=4.83566):
    return {"action": "weather", "latitude": latitude, "longitude": longitude}


class WorldWeatherTests(unittest.IsolatedAsyncioTestCase):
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
            {"current": {"time": now - 1000, "weather_code": 63}},
            OSError("network down"),
            {"current": {"time": now + 920, "weather_code": 71}},
        ])
        weather = WorldWeather(clock=lambda: now, fetch=fetch)
        first, second = await asyncio.gather(
            weather.request(request_at()), weather.request(request_at(45.76404, 4.83567)),
        )
        self.assertEqual(first, second)
        self.assertEqual(first, {"status": "ready", "condition": "rain", "observed_at": now - 1000,
                                 "expires_at": now + 800, "source": "open-meteo"})
        fetch.assert_called_once_with("https://api.open-meteo.com/v1/forecast", {
            "latitude": 45.764, "longitude": 4.8357, "current": "weather_code",
            "timeformat": "unixtime", "timezone": "GMT", "forecast_days": 1,
        })
        now += 800
        expired = await weather.request(request_at())
        self.assertEqual(expired, {"status": "unavailable", "condition": "unknown", "observed_at": None,
                                   "expires_at": None, "source": "open-meteo"})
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
