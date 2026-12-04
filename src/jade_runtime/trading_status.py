"""Read and project trading data from the private Hyperliquid dashboard."""

import asyncio
import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal

import httpx2 as httpx

from .trading_details import trading_details
from .trading_quotes import read_market_quotes

_ORIGIN = re.compile(
    r"https://((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+ts\.net):8443/?",
    re.ASCII | re.IGNORECASE,
)
_OVERVIEW_PATH = "/api/mainnet/overview"
_POCKET_REVISION_PATH = "/api/mainnet/pockets/revision"
_MAX_BYTES = 1024 * 1024
_TIMEOUT_SECONDS = 5


class TradingStatusUnavailable(RuntimeError):
    """The report cannot be retrieved or the response schema is unsupported."""

    def __init__(self) -> None:
        super().__init__("Le relevé Hyperliquid est indisponible.")


@dataclass(frozen=True)
class TradingReport:
    observation_age: str | None
    details: dict = field(repr=False)

    def for_asset(self, target: str, *, history: bool = False) -> dict:
        if not target:
            if history:
                return self.details
            return {**self.details,
                    "assets": {coin: _recent(asset) for coin, asset in self.details["assets"].items()},
                    "closed_positions": _first_two(self.details.get("closed_positions")),
                    "recent_checks": _first_two(self.details.get("recent_checks"))}
        key = target.strip().casefold()
        account_view = {"service": self.details["service"], "account": self.details["account"]}
        if key == "account":
            return account_view
        assets = self.details["assets"]
        match = [coin for coin in assets if coin.casefold() == key]
        if not match:
            match = [coin for coin, asset in assets.items()
                     if coin.rsplit(":", 1)[-1].casefold() == key or (asset.get("name") or "").casefold() == key]
        if len(match) != 1:
            return {**account_view,
                    "asset_lookup": "ambiguous" if match else "not_found",
                    "available_assets": match or list(assets)}
        coin = match[0]
        return {**account_view, "assets": {coin: assets[coin] if history else _recent(assets[coin])},
                "strategies": self.details["strategies"], "quote_received_at": self.details["quote_received_at"],
                "protection_alerts": [alert for alert in self.details.get("protection_alerts") or ()
                                      if alert.get("coin") == coin]}


def _first_two(rows):
    return rows[:2] if isinstance(rows, list) else rows


def _recent(asset: dict) -> dict:
    economics = asset.get("economics")
    if isinstance(economics, dict):
        economics = {**economics, "closed_positions": _first_two(economics.get("closed_positions"))}
    return {**asset, "economics": economics, "checks": _first_two(asset.get("checks"))}


class TradingStatusReader:
    def __init__(self, dashboard_url: str):
        match = _ORIGIN.fullmatch(dashboard_url) if (
            isinstance(dashboard_url, str) and len(dashboard_url) <= 270
        ) else None
        if match is None:
            raise TradingStatusUnavailable()
        self._origin = f"https://{match[1].lower()}:8443"

    async def read(self) -> TradingReport:
        try:
            async with asyncio.timeout(_TIMEOUT_SECONDS):
                body, revision = await asyncio.gather(self._fetch(), self._pocket_revision())
            payload = _decode(body)
        except (httpx.HTTPError, TimeoutError, ValueError, RecursionError, ArithmeticError):
            raise TradingStatusUnavailable() from None
        if (
            not isinstance(payload, dict)
            or type(payload.get("version")) is not int
            or payload["version"] != 1
            or payload.get("network") != "mainnet"
            or type(payload.get("service_up")) is not bool
        ):
            raise TradingStatusUnavailable()
        age = _age(payload.get("observation_age_ms"))
        details = trading_details(payload, pocket_revision=revision)
        quotes = await read_market_quotes(details["assets"])
        received_at = datetime.now(UTC)
        details["quote_received_at"] = received_at.isoformat(timespec="seconds") if quotes else None
        total_pnl = details["account"]["total_net_pnl"]
        pnl_at = total_pnl["observed_at"]
        if pnl_at is not None:
            total_pnl["age"] = _age(round((received_at - datetime.fromisoformat(pnl_at)).total_seconds() * 1000))
        for coin, data in details["assets"].items():
            data["public_mid_price_usd"] = quotes.get(coin)
        return TradingReport(age, details)

    async def _pocket_revision(self) -> dict | None:
        # Optional outside the main service. An older installation can still
        # answer using the overview on its own.
        try:
            async with asyncio.timeout(1.5):
                result = _decode(await self._fetch(_POCKET_REVISION_PATH))
        except (TradingStatusUnavailable, httpx.HTTPError, TimeoutError, ValueError,
                RecursionError, ArithmeticError):
            return None
        return result if isinstance(result, dict) else None

    async def _fetch(self, path=_OVERVIEW_PATH) -> bytes:
        async with httpx.AsyncClient(
            timeout=_TIMEOUT_SECONDS, follow_redirects=False, trust_env=False,
        ) as client:
            async with client.stream(
                "GET", self._origin + path,
                headers={"Accept": "application/json", "Accept-Encoding": "identity"},
            ) as response:
                content_type = response.headers.get("content-type", "").split(";", 1)[0].strip()
                if (
                    response.status_code != 200
                    or content_type.lower() != "application/json"
                    or response.headers.get("content-encoding", "identity").lower() != "identity"
                ):
                    raise TradingStatusUnavailable()
                body = bytearray()
                async for chunk in response.aiter_raw():
                    if len(body) + len(chunk) > _MAX_BYTES:
                        raise TradingStatusUnavailable()
                    body.extend(chunk)
                return bytes(body)


def _reject_constant(_value: str) -> None:
    raise ValueError("Non-standard JSON number")


def _decode(body: bytes):
    return json.loads(body, parse_float=Decimal, parse_constant=_reject_constant,
                      object_pairs_hook=_unique_object)


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def _age(value: object) -> str | None:
    if type(value) is not int or not 0 <= value <= 3_155_760_000_000:
        return None
    seconds = value // 1_000
    hours, seconds = divmod(seconds, 3_600)
    minutes, seconds = divmod(seconds, 60)
    if hours:
        return f"{hours} h {minutes:02} min"
    if minutes:
        return f"{minutes} min {seconds:02} s"
    return f"{seconds} s"
