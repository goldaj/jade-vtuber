"""Read a private Hyperliquid dashboard and render a restricted owner report."""

import asyncio
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal

import httpx2 as httpx


_ORIGIN = re.compile(
    r"https://((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+ts\.net):8443/?",
    re.ASCII | re.IGNORECASE,
)
_OVERVIEW_PATH = "/api/mainnet/overview"
_MAX_BYTES = 1024 * 1024
_TIMEOUT_SECONDS = 6
_REPORT_LIMIT = 3000
_COIN = re.compile(r"(?:[a-z0-9]{1,16}:)?[A-Za-z0-9._-]{1,32}", re.ASCII)
_DECIMAL = re.compile(r"[+-]?[0-9]{1,16}(?:\.[0-9]{1,24})?(?:[eE][+-]?[0-9]{1,2})?")
_ISO_INSTANT = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})"
)
_SIDES = {"LONG": "long", "SHORT": "short"}
_CHECKS = {"BUY": "achat", "SELL": "vente", "EXIT": "sortie", "HOLD": "maintien"}
_FUNDING = {"green": "financée", "orange": "partiellement financée", "red": "non financée"}
_ALERTS = {
    "UNMANAGED": "position non gérée",
    "UNPROTECTED": "protection absente",
    "PENDING_PROTECTION": "protection en attente",
    "EMERGENCY_EXIT_PENDING": "sortie d’urgence en attente",
    "PROTECTION_CHECK_FAILED": "contrôle de protection en échec",
    "EXECUTION_CHECK_FAILED": "contrôle d’exécution en échec",
    "EXIT_PROVENANCE_PENDING": "origine de la sortie à confirmer",
    "RETIRED_STRATEGY_POSITION": "position d’une stratégie retirée",
    "OBSERVATION_RETRY": "nouvelle observation attendue",
    "CONFIGURATION_INVALID": "configuration invalide",
    "RISK_INCIDENTS_OVERFLOW": "liste des incidents incomplète",
    "ENTRY_RECONCILIATION_PENDING": "rapprochement des entrées en cours",
}


class TradingStatusUnavailable(RuntimeError):
    """The report cannot be retrieved or the response schema is unsupported."""

    def __init__(self) -> None:
        super().__init__("Le relevé Hyperliquid est indisponible.")


@dataclass(frozen=True)
class TradingReport:
    text: str = field(repr=False)
    service_up: bool
    observation_age: str | None


class TradingStatusReader:
    def __init__(self, dashboard_url: str):
        match = _ORIGIN.fullmatch(dashboard_url) if (
            isinstance(dashboard_url, str) and len(dashboard_url) <= 270
        ) else None
        if match is None:
            raise TradingStatusUnavailable()
        self._url = f"https://{match[1].lower()}:8443{_OVERVIEW_PATH}"

    async def read(self) -> TradingReport:
        try:
            async with asyncio.timeout(_TIMEOUT_SECONDS):
                body = await self._fetch()
            payload = json.loads(
                body, parse_float=Decimal, parse_constant=_reject_constant,
                object_pairs_hook=_unique_object,
            )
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
        return TradingReport(_render(payload, age), payload["service_up"], age)

    async def _fetch(self) -> bytes:
        async with httpx.AsyncClient(
            timeout=_TIMEOUT_SECONDS, follow_redirects=False, trust_env=False,
        ) as client:
            async with client.stream(
                "GET", self._url,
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


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def _coin(value: object) -> str | None:
    if not isinstance(value, str) or not _COIN.fullmatch(value):
        return None
    return value


def _known(value: object, mapping: dict[str, str]) -> str | None:
    return mapping.get(value) if isinstance(value, str) else None


def _number(value: object, *, places: int = 2) -> str | None:
    if type(value) is int or (isinstance(value, str) and _DECIMAL.fullmatch(value)):
        value = Decimal(value)
    if not isinstance(value, Decimal) or not value.is_finite() or not -10**15 <= value <= 10**15:
        return None
    if value and value.adjusted() < -places:
        threshold = f"{Decimal(1).scaleb(-places):f}".replace(".", ",")
        return f"entre −{threshold} et 0" if value < 0 else f"entre 0 et {threshold}"
    formatted = f"{value:,.{places}f}"
    if places > 2:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted.replace(",", " ").replace(".", ",")


def _metric(label: str, value: object, unit: str = "USD", *, places: int = 2) -> str:
    number = _number(value, places=places)
    if number is None:
        return f"{label} indisponible"
    return f"{label} {number} {unit}".rstrip()


def _instant(value: object) -> str | None:
    if type(value) is int and 946_684_800_000 <= value < 4_102_444_800_000:
        stamp = datetime.fromtimestamp(value / 1_000, UTC)
    elif isinstance(value, str) and _ISO_INSTANT.fullmatch(value) and "2000" <= value[:4] <= "2099":
        try:
            stamp = datetime.fromisoformat(value).astimezone(UTC)
        except ValueError:
            return None
    else:
        return None
    return stamp.strftime("%d/%m/%Y %H:%M:%S UTC")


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


def _position(row: dict) -> str | None:
    coin = _coin(row.get("coin"))
    side = _known(row.get("side"), _SIDES)
    if coin is None or side is None:
        return None
    size = row.get("size", row.get("size_btc"))
    details = [
        _metric("quantité", size, "", places=8),
        _metric("exposition", row.get("notional_usd")),
        _metric("entrée", row.get("entry_price"), places=6),
        _metric("PnL latent", row.get("unrealized_pnl_usd")),
    ]
    stop = _number(row.get("stop_price_usd"), places=6)
    if stop is not None:
        details.append(f"stop {stop} USD")
    if row.get("protection_confirmed") is True:
        details.append("protection confirmée")
    elif row.get("native_stop_required") is True:
        details.append("protection non confirmée")
    return f"{coin} {side} · " + " · ".join(details)


def _alert(row: dict) -> str | None:
    coin = _coin(row.get("coin"))
    state = _known(row.get("state"), _ALERTS)
    return f"{coin} · {state}" if coin and state else None


def _pocket(row: dict) -> str | None:
    if (coin := _coin(row.get("coin"))) is None:
        return None
    details = []
    if funding := _known(row.get("funding_status"), _FUNDING):
        details.append(funding)
    if row.get("selected") is False:
        details.append("hors sélection")
    details.extend([
        _metric("capital", row.get("capital_usdc"), "USDC"),
        _metric("PnL net", row.get("net_pnl_usdc"), "USDC"),
    ])
    for field, label in (
        ("contributed_usdc", "apport"), ("target_usdc", "cible"), ("observed_fees_usdc", "frais"),
    ):
        if (value := _number(row.get(field))) is not None:
            details.append(f"{label} {value} USDC")
    return f"{coin} · " + " · ".join(details)


def _closed_position(row: dict) -> str | None:
    if (closed := _instant(row.get("closed_at"))) is None:
        return None
    side = _known(row.get("side"), _SIDES)
    if side is None:
        return None
    coin = _coin(row.get("coin")) or ""
    name = f"{coin} {side}".strip()
    pnl = _metric("PnL net", row.get("net_pnl_usd"))
    fees = _metric("frais", row.get("fees_usd"))
    return f"{name} · {closed} · {pnl} · {fees}"


def _check(row: dict) -> str | None:
    coin = _coin(row.get("coin"))
    action = _known(row.get("action"), _CHECKS)
    stamped = _instant(row.get("time"))
    return f"{coin} · {action} · {stamped}" if coin and action and stamped else None


def _section(
    lines: list[str], title: str, raw: object, render: Callable[[dict], str | None],
    maximum: int, *, empty: str,
) -> None:
    if not isinstance(raw, list):
        lines.append(f"{title} · indisponibles")
        return
    if not raw:
        lines.append(f"{title} · {empty}")
        return
    display = [
        text for row in raw[:maximum]
        if isinstance(row, dict) and (text := render(row)) is not None
    ]
    lines.append(f"{title} · {len(raw)}")
    lines.extend(f"• {text}" for text in display)
    if remaining := len(raw) - len(display):
        lines.append(f"• {remaining} autre(s) entrée(s) non affichée(s).")


def _render(payload: dict, age: str | None) -> str:
    service = "actif" if payload["service_up"] else "indisponible"
    lines = [f"Hyperliquid · compte réel · service {service}"]
    stamped = _instant(payload.get("observed_at"))
    if stamped or age:
        observation = f"Relevé {stamped}" if stamped else "Relevé"
        lines.append(f"{observation} · âge {age}" if age else observation)
    else:
        lines.append("Heure du relevé indisponible")
    lines.append(" · ".join([
        _metric("Équité", payload.get("equity_usd")),
        _metric("Disponible", payload.get("free_usdc"), "USDC"),
        _metric("Exposition brute", payload.get("gross_exposure_usd")),
    ]))
    if payload.get("execution_reconciliation_pending") is True:
        lines.append("Rapprochement des exécutions en cours.")
    if payload.get("signatures_enabled") is False:
        lines.append("Signature des ordres désactivée sur le bot.")

    if payload.get("economics_scope") == "OBSERVED_WINDOW_ONLY":
        net = payload.get("observed_realized_net_usd")
        fees = payload.get("observed_fees_usd")
        start = _instant(payload.get("observed_economics_since_ms"))
        period = f"Fenêtre observée à partir du {start}" if start else "Fenêtre observée"
    else:
        net = payload.get("net_pnl_usd")
        fees = payload.get("fees_usd")
        period = "Historique calculé par le tableau de bord"
    lines.append(f"{period} · {_metric('PnL net réalisé', net)} · {_metric('frais', fees)}")

    _section(lines, "Alertes de protection", payload.get("protection_alerts"), _alert, 6,
             empty="aucune signalée")
    positions_empty = "aucune au relevé" if stamped else "indisponibles"
    _section(lines, "Positions ouvertes", payload.get("open_positions"), _position, 6,
             empty=positions_empty)

    pocket = payload.get("pocket_control")
    if isinstance(pocket, dict):
        if mark := _instant(pocket.get("valuation_at")):
            lines.append(f"Valorisation des poches au {mark}")
        if pending := _number(pocket.get("pending_usdc")):
            lines.append(f"USDC en attente d’affectation · {pending}")
        if pocket.get("unexplained_movement") is True:
            lines.append("Mouvement de fonds à rapprocher.")
        _section(lines, "Poches", pocket.get("assets"), _pocket, 8, empty="aucune")
    elif payload.get("pocket_mode") is True:
        lines.append("Poches · indisponibles")

    if payload.get("closed_positions"):
        _section(lines, "Dernières clôtures", payload["closed_positions"], _closed_position, 3,
                 empty="aucune")
    if payload.get("hourly_checks"):
        _section(lines, "Derniers signaux", payload["hourly_checks"], _check, 3, empty="aucun")

    report = "\n".join(lines)
    if len(report) <= _REPORT_LIMIT:
        return report
    notice = "\nAffichage limité."
    return report[:_REPORT_LIMIT - len(notice)].rsplit("\n", 1)[0] + notice
