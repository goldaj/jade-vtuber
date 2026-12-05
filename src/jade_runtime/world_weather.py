"""Open-Meteo data for a phone position or selected city in the private mobile salon."""
from __future__ import annotations

import asyncio
from collections import OrderedDict
from http.client import HTTPException
import json
import re
import time
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


_SEARCH_URL = "https://geocoding-api.open-meteo.com/v1/search"
_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
_TIMEOUT = 4
_MAX_BODY = 32_768
_CACHE_SIZE = 24
_CACHE_SECONDS = 15 * 60
_MAX_OBSERVATION_AGE = 30 * 60
_RETRY_SECONDS = 120
_MAX_PLACES = 5
_TIME_ZONE = re.compile(r"[A-Za-z][A-Za-z0-9_+-]*(?:/[A-Za-z0-9_+-]+)*", re.ASCII)
_CONDITIONS = {
    code: condition
    for condition, codes in {
        "clear": (0, 1),
        "cloud": (2, 3),
        "fog": (45, 48),
        "rain": (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82),
        "snow": (71, 73, 75, 77, 85, 86),
        "storm": (95, 96, 97, 99),
    }.items()
    for code in codes
}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _fetch(url: str, params: dict) -> dict:
    # Query strings contain the city or its coordinates. urllib does not
    # routinely log URLs, and only the fixed provider receives the query.
    request = Request(url + "?" + urlencode(params), headers={
        "Accept": "application/json", "Accept-Encoding": "identity",
    })
    opener = build_opener(ProxyHandler({}), _NoRedirect())
    with opener.open(request, timeout=_TIMEOUT) as response:
        if (response.status != 200 or response.headers.get_content_type() != "application/json"
                or response.headers.get("Content-Encoding", "identity").lower() != "identity"):
            raise ValueError("unexpected weather response")
        raw = response.read(_MAX_BODY + 1)
    if len(raw) > _MAX_BODY:
        raise ValueError("weather response too large")
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("error"):
        raise ValueError("invalid weather response")
    return data


def _coordinates(latitude, longitude) -> tuple[float, float]:
    if (type(latitude) not in (int, float) or not -90 <= latitude <= 90
            or type(longitude) not in (int, float) or not -180 <= longitude <= 180):
        raise ValueError("invalid weather coordinates")
    return round(float(latitude), 4), round(float(longitude), 4)


def _place_label(value) -> str:
    if isinstance(value, str) and value.isprintable():
        return " ".join(value[:100].split())
    return ""


def _places(data: dict) -> list:
    rows = data.get("results", [])
    if not isinstance(rows, list):
        raise ValueError("invalid geocoding results")
    results = []
    for row in rows[:_MAX_PLACES]:
        if not isinstance(row, dict):
            continue
        name = _place_label(row.get("name"))
        if not name:
            continue
        try:
            latitude, longitude = _coordinates(row.get("latitude"), row.get("longitude"))
        except ValueError:
            continue
        labels = dict.fromkeys(
            _place_label(row.get(field)) for field in ("name", "admin2", "admin1", "country")
        )
        zone = row.get("timezone")
        results.append({
            "label": ", ".join(filter(None, labels))[:200],
            "latitude": latitude,
            "longitude": longitude,
            "time_zone": zone if isinstance(zone, str) and len(zone) <= 64
            and _TIME_ZONE.fullmatch(zone) else None,
        })
    return results


def _unavailable_weather() -> dict:
    return {"status": "unavailable", "condition": "unknown", "observed_at": None,
            "expires_at": None, "source": "open-meteo"}


class WorldWeather:
    """Lazy weather lookups with a bounded in-memory cache shared by the salon."""

    def __init__(self, *, clock=time.time, fetch=_fetch):
        self._clock = clock
        self._fetch = fetch
        self._lock = asyncio.Lock()
        self._cache = OrderedDict()

    async def request(self, payload) -> dict:
        if isinstance(payload, dict) and payload.get("action") == "search" and set(payload) == {"action", "query"}:
            query = payload["query"]
            if not isinstance(query, str) or not query.isprintable() or not 2 <= len(query.strip()) <= 80:
                raise ValueError("invalid city search")
            return await self._search(query.strip())
        if (isinstance(payload, dict) and payload.get("action") == "weather"
                and set(payload) == {"action", "latitude", "longitude"}):
            return await self._weather(_coordinates(payload["latitude"], payload["longitude"]))
        raise ValueError("invalid weather request")

    async def _search(self, query: str) -> dict:
        try:
            data = await asyncio.to_thread(self._fetch, _SEARCH_URL, {
                "name": query, "count": _MAX_PLACES, "language": "fr",
            })
            return {"status": "ready", "places": _places(data)}
        except (OSError, HTTPException, ValueError, RecursionError):
            return {"status": "unavailable", "places": []}

    async def _weather(self, location: tuple[float, float]) -> dict:
        async with self._lock:
            now = int(self._clock())
            entry = self._cache.get(location)
            if entry is not None and now < entry[0]:
                self._cache.move_to_end(location)
                return entry[1]
            latitude, longitude = location
            try:
                data = await asyncio.to_thread(self._fetch, _WEATHER_URL, {
                    "latitude": latitude, "longitude": longitude, "current": "weather_code",
                    "timeformat": "unixtime", "timezone": "GMT", "forecast_days": 1,
                })
            except (OSError, HTTPException, ValueError, RecursionError):
                data = {}
            now = int(self._clock())
            current = data.get("current")
            code = current.get("weather_code") if isinstance(current, dict) else None
            observed_at = current.get("time") if isinstance(current, dict) else None
            condition = _CONDITIONS.get(code) if type(code) is int else None
            if condition and type(observed_at) is int and now - _MAX_OBSERVATION_AGE < observed_at <= now:
                expires_at = min(now + _CACHE_SECONDS, observed_at + _MAX_OBSERVATION_AGE)
                result = {"status": "ready", "condition": condition, "observed_at": observed_at,
                          "expires_at": expires_at, "source": "open-meteo"}
                refresh_at = expires_at
            else:
                result = _unavailable_weather()
                refresh_at = now + _RETRY_SECONDS
            self._cache[location] = refresh_at, result
            self._cache.move_to_end(location)
            if len(self._cache) > _CACHE_SIZE:
                self._cache.popitem(last=False)
            return result
