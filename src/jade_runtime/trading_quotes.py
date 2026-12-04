"""Read exact public Hyperliquid mid prices for the bot's perpetual contracts."""

import asyncio
from collections.abc import Iterable
from decimal import Decimal
from itertools import islice
import json
import re

import httpx2 as httpx


_INFO_URL = "https://api.hyperliquid.xyz/info"
_TIMEOUT_SECONDS = 2.5
_MAX_ASSETS = 32
_MAX_DEXES = 4
_MAX_BYTES = 1024 * 1024
_ASSET = re.compile(r"(?:[a-z0-9]{1,16}:)?[A-Za-z0-9._-]{1,32}", re.ASCII)
_PRICE = re.compile(r"[0-9]{1,24}(?:\.[0-9]{1,24})?")


def _mid_prices(payload: object, assets: set[str]) -> dict[str, str]:
    if not isinstance(payload, list) or len(payload) != 2:
        return {}
    metadata, contexts = payload
    universe = metadata.get("universe") if isinstance(metadata, dict) else None
    if not isinstance(universe, list) or not isinstance(contexts, list) or len(universe) != len(contexts):
        return {}
    prices = {}
    for market, context in zip(universe, contexts):
        if not isinstance(market, dict) or not isinstance(context, dict):
            continue
        name, mid = market.get("name"), context.get("midPx")
        if (isinstance(name, str) and name in assets
                and isinstance(mid, str) and _PRICE.fullmatch(mid) and Decimal(mid) > 0):
            prices[name] = mid
    return prices


async def read_market_quotes(assets: Iterable[str]) -> dict[str, str]:
    """Return available midPx strings; rows with no quote are absent."""
    contracts_by_dex: dict[str, set[str]] = {}
    for asset in islice(assets, _MAX_ASSETS):
        if not isinstance(asset, str) or not _ASSET.fullmatch(asset):
            continue
        prefix, separator, _ = asset.partition(":")
        dex = prefix if separator else ""
        if dex in contracts_by_dex or len(contracts_by_dex) < _MAX_DEXES:
            contracts_by_dex.setdefault(dex, set()).add(asset)
    if not contracts_by_dex:
        return {}

    prices: dict[str, str] = {}
    async with httpx.AsyncClient(
        timeout=_TIMEOUT_SECONDS, follow_redirects=False, trust_env=False,
    ) as client:
        async def read_dex(dex: str, contracts: set[str]) -> None:
            try:
                # The public Info API uses POST for reads. No exact portfolio
                # symbols, account identifier or credential enter the request.
                async with client.stream(
                    "POST", _INFO_URL, json={"type": "metaAndAssetCtxs", "dex": dex},
                    headers={"Accept": "application/json", "Accept-Encoding": "identity"},
                ) as response:
                    if (response.status_code != 200
                            or response.headers.get("content-encoding", "identity").lower() != "identity"):
                        return
                    body = bytearray()
                    async for chunk in response.aiter_raw():
                        if len(body) + len(chunk) > _MAX_BYTES:
                            return
                        body.extend(chunk)
                prices.update(_mid_prices(json.loads(body), contracts))
            except (httpx.HTTPError, ValueError, RecursionError):
                return

        try:
            async with asyncio.timeout(_TIMEOUT_SECONDS):
                await asyncio.gather(*(read_dex(dex, contracts) for dex, contracts in contracts_by_dex.items()))
        except TimeoutError:
            pass
    return prices
