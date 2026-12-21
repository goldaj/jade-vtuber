"""Open-Meteo data for a phone position or selected city in the private mobile salon."""
from __future__ import annotations

import asyncio
from collections import OrderedDict
from http.client import HTTPException
import json
import re
import time
import unicodedata
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .home_life import LANDMARKS


_SEARCH_URL = "https://geocoding-api.open-meteo.com/v1/search"
_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
_TIMEOUT = 4
_MAX_BODY = 32_768
_CACHE_SIZE = 24
_CACHE_SECONDS = 15 * 60
_MAX_OBSERVATION_AGE = 30 * 60
_RETRY_SECONDS = 120
_MAX_PLACES = 5
_REPORT_TTL = 300
_REPORT_LIMIT = 8
_REPORT_FIELDS = {"action", "instance", "sequence", "visible", "room", "phase", "season",
                  "condition", "observed_at", "expires_at", "latitude", "longitude", "label"}
_INSTANCE = re.compile(r"[A-Za-z0-9_-]{12,64}", re.ASCII)
_ROOMS = tuple(LANDMARKS)
_PHASES = (None, "dawn", "day", "dusk", "night")
_SEASONS = (None, "spring", "summer", "autumn", "winter")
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
# Only complete observations have an illustration. The no-weather state uses
# the original bedroom. The gateway and release exporter share this allowlist.
BEDROOM_EXTERIORS = tuple(
    f"exterior/{season}/{condition}/{phase}.webp"
    for season in _SEASONS if season
    for condition in sorted(set(_CONDITIONS.values()))
    for phase in _PHASES if phase
)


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


def _city_query(value) -> str:
    if not isinstance(value, str) or not value.isprintable() or not 2 <= len(value.strip()) <= 80:
        raise ValueError("invalid city search")
    return value.strip()


def _city_key(value: str) -> str:
    name = value.split(",", 1)[0].strip().casefold()
    return "".join(char for char in unicodedata.normalize("NFKD", name)
                   if not unicodedata.combining(char))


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


def _unavailable_weather(status="unavailable") -> dict:
    return {"status": status, "condition": "unknown", "observed_at": None,
            "expires_at": None, "source": "open-meteo", "temperature_c": None}


class WorldWeather:
    """Lazy weather lookups with a bounded in-memory cache shared by the salon."""

    def __init__(self, *, clock=time.time, fetch=_fetch):
        self._clock = clock
        self._fetch = fetch
        self._lock = asyncio.Lock()
        self._cache = OrderedDict()
        self._reports = OrderedDict()

    async def request(self, payload) -> dict:
        if not isinstance(payload, dict):
            raise ValueError("invalid weather request")
        action = payload.get("action")
        if action == "search" and set(payload) == {"action", "query"}:
            return await self._search(_city_query(payload["query"]))
        if action == "weather" and set(payload) == {"action", "latitude", "longitude"}:
            return await self._weather(_coordinates(payload["latitude"], payload["longitude"]))
        if action == "report" and set(payload) == _REPORT_FIELDS:
            return {"status": "accepted" if self._report(payload) else "ignored"}
        raise ValueError("invalid weather request")

    def _recent_reports(self, now):
        for key, (reported_at, _) in list(self._reports.items()):
            if not 0 <= now - reported_at < _REPORT_TTL:
                del self._reports[key]
        return list(self._reports.values())

    def _report(self, payload):
        instance, sequence, visible = (payload[key] for key in ("instance", "sequence", "visible"))
        room, phase, season, condition = (payload[key] for key in ("room", "phase", "season", "condition"))
        if (not isinstance(instance, str) or not _INSTANCE.fullmatch(instance)
                or type(sequence) is not int or not 1 <= sequence <= 2**31 - 1
                or type(visible) is not bool or room not in _ROOMS
                or phase not in _PHASES or season not in _SEASONS):
            raise ValueError("invalid scene report")
        now = self._clock()
        observed_at, expires_at = payload["observed_at"], payload["expires_at"]
        if "window" not in LANDMARKS[room] and any(
                item is not None for item in (phase, season, condition, observed_at, expires_at)):
            raise ValueError("windowless room cannot display weather")
        if condition is None or condition == "unknown":
            if observed_at is not None or expires_at is not None:
                raise ValueError("unexpected displayed weather times")
            condition = None
        elif (condition not in _CONDITIONS.values() or type(observed_at) is not int
              or type(expires_at) is not int or observed_at > now
              or not 0 < expires_at - observed_at <= _MAX_OBSERVATION_AGE):
            raise ValueError("invalid displayed weather")
        latitude, longitude, label = (payload[key] for key in ("latitude", "longitude", "label"))
        location = None if latitude is None and longitude is None else _coordinates(latitude, longitude)
        if label is not None and (not isinstance(label, str) or not label.strip()
                                  or len(label) > 200 or not label.isprintable() or location is None):
            raise ValueError("invalid scene location label")
        self._recent_reports(now)
        previous = self._reports.get(instance)
        if previous is not None and sequence <= previous[1]["sequence"]:
            return False
        self._reports[instance] = (now, {
            "sequence": sequence, "visible": visible, "location": location, "label": label,
            "display": {"room": room, "phase": phase, "season": season, "condition": condition,
                        "observed_at": observed_at, "expires_at": expires_at},
        })
        self._reports.move_to_end(instance)
        if len(self._reports) > _REPORT_LIMIT:
            self._reports.popitem(last=False)
        return True

    async def consult(self, target: str = "") -> dict:
        """Read the reported scene and current provider weather independently."""
        now = self._clock()
        recent = self._recent_reports(now)
        visible = [(at, item) for at, item in recent if item["visible"]]
        displays = [(at, item["display"]) for at, item in visible
                    if item["display"]["expires_at"] is None or item["display"]["expires_at"] > now]
        display = {"status": "inconnu"}
        if displays:
            at, latest = displays[-1]
            appearance = ("room", "phase", "season", "condition")
            if any(any(item[key] != latest[key] for key in appearance) for _, item in displays):
                display = {"status": "ambigu"}
            else:
                mode = "synchronise" if any(latest[key] is not None for key in appearance[1:]) else "original"
                display = {"status": "rapporté", "mode": mode, "age_seconds": round(now - at), **latest}

        label = None
        location = None
        status = "location_unknown"
        candidates = []
        if target:
            search = await self._search(_city_query(target))
            if search["status"] != "ready":
                status = "unavailable"
            else:
                places = search["places"]
                exact = [place for place in places if _city_key(place["label"]) == _city_key(target)]
                matches = exact or places
                if len(matches) == 1:
                    place = matches[0]
                    location = (place["latitude"], place["longitude"])
                    label = place["label"]
                elif matches:
                    status = "ambiguous"
                    candidates = [place["label"] for place in matches]
        else:
            locations = {item["location"]: item["label"] for _, item in visible or recent}
            if len(locations) > 1:
                status = "ambiguous"
            elif locations:
                location, label = next(iter(locations.items()))
        weather = await self._weather(location) if location is not None else _unavailable_weather(status)
        age = round(max(0, self._clock() - weather["observed_at"])) if weather["observed_at"] is not None else None
        weather = {**weather, "label": label, "age_seconds": age}
        if candidates:
            weather["candidates"] = candidates
        return {"display": display, "weather": weather}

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
                    "latitude": latitude, "longitude": longitude, "current": "weather_code,temperature_2m",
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
                temperature = current.get("temperature_2m")
                if type(temperature) not in (int, float) or not -100 <= temperature <= 100:
                    temperature = None
                result = {"status": "ready", "condition": condition, "observed_at": observed_at,
                          "expires_at": expires_at, "source": "open-meteo", "temperature_c": temperature}
                refresh_at = expires_at
            else:
                result = _unavailable_weather()
                refresh_at = now + _RETRY_SECONDS
            self._cache[location] = refresh_at, result
            self._cache.move_to_end(location)
            if len(self._cache) > _CACHE_SIZE:
                self._cache.popitem(last=False)
            return result
