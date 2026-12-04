"""Typed projection of shareable data from Hyperliquid dashboard reads."""

from datetime import datetime
from decimal import Decimal
import re

from .disclosure import contains_secret


_MAX_ASSETS = 64
_MAX_HISTORY = 24
_COIN = re.compile(r"(?:[a-z0-9]{1,16}:)?[A-Za-z0-9][A-Za-z0-9._-]{0,31}", re.ASCII)
_STRATEGY = re.compile(r"(?:pilot|sweep)-[a-z0-9-]{1,60}-v[1-9][0-9]{0,3}", re.ASCII)
_DECIMAL = re.compile(r"[+-]?[0-9]{1,18}(?:\.[0-9]{1,30})?(?:[eE][+-]?[0-9]{1,2})?")
_ISO_INSTANT = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})"
)
_SIDES = {"LONG", "SHORT"}
_MODES = {"MULTI_ASSET_LIVE", "MULTI_ASSET_UNAVAILABLE",
          "DRAFT_ONLY_NOT_CONNECTED_TO_LIVE_RUNTIME"}
_ALERTS = frozenset("""
    UNMANAGED UNPROTECTED PENDING_PROTECTION EMERGENCY_EXIT_PENDING
    PROTECTION_CHECK_FAILED EXECUTION_CHECK_FAILED EXIT_PROVENANCE_PENDING
    RETIRED_STRATEGY_POSITION OBSERVATION_RETRY CONFIGURATION_INVALID
    RISK_INCIDENTS_OVERFLOW ENTRY_RECONCILIATION_PENDING
""".split())
_ACTIONS = _ALERTS | frozenset("""
    BUY SELL EXIT HOLD NONE UNKNOWN SIGNAL CHECK SKIPPED ADOPTED PROTECTED
    PENDING_ENTRY PENDING_CLOSE ENTRY_FILLED ENTRY_CONFIRMED CLOSE_FILLED
    CLOSE_CONFIRMED FLAT CLOSED OPENED MONITORED UNAVAILABLE RECONCILED
    RECOVERED WAIT NO_ACTION
""".split())
_REASONS = _ALERTS | frozenset("""
    TREND_EXIT TREND_ENTRY_LONG TREND_ENTRY_SHORT TREND_HOLD_LONG TREND_HOLD_SHORT
    NO_TREND DAILY_ENTRY_WINDOW_CLOSED ALREADY_OWNED_OR_ATTEMPTED
    BATCH_RECONCILIATION_REQUIRED CANDLE_UNAVAILABLE CAPITAL_STOP_UNVERIFIED
    CLOSE_ACK_RECEIVED CLOSE_ALREADY_ATTEMPTED CLOSE_ENTRY_FILL_UNVERIFIED CLOSE_OWNERSHIP_UNVERIFIED
    CLOSE_POSITION_CHANGED CLOSE_POSITION_FLAT EMERGENCY_ACCOUNT_CHANGED
    EMERGENCY_ACCOUNT_STALE EMERGENCY_CLOSE_PREFLIGHT_UNVERIFIED
    EMERGENCY_ENTRY_NOT_SUBMITTED EMERGENCY_FLAT_OBSERVED EMERGENCY_INTENT_INVALID
    EMERGENCY_ORDER_ATTEMPTS_EXHAUSTED EMERGENCY_RECONCILIATION_FAILED
    EMERGENCY_REQUIRES_OWNED_POSITION ENTRY_ACK_RECEIVED ENTRY_API_BUDGET_WAIT ENTRY_CONTEXT_CHANGED
    FILL_HISTORY_RECONCILIATION_REQUIRED FLAT_RECONCILIATION_FAILED
    FUNDING_UNQUALIFIED INITIAL_NATIVE_STOP_UNVERIFIED INSUFFICIENT_REAL_MARGIN
    INVALID_DAILY_RISK_LEDGER LEGACY_MIGRATION_UNVERIFIED LEGACY_PROTECTED_POSITION
    LEVERAGE_NOT_CONFIRMED MARKET_INVALID MARKET_UNQUALIFIED NATIVE_STOP_OBSERVED
    NATIVE_STOP_ORDERSTATUS_VERIFIED NATIVE_STOP_RECOVERY_GRACE
    POCKET_ENTRY_BUDGET_UNVERIFIED POCKET_ENTRY_COST_EXCEEDED POCKET_NOT_FUNDED
    POCKET_RECONCILIATION_REQUIRED POSITION_MONITORING_CAPACITY
    POSITION_PROVENANCE_UNVERIFIED PREVIOUS_EMERGENCY_ORDER_NOT_TERMINAL
    QUOTE_EXPIRED_BEFORE_SIGNING QUOTE_STALE SIGNAL_BOUNDARY_INVALID
    SIGNAL_UNAVAILABLE SIZE_BELOW_MINIMUM STOP_ATTEMPT_AMBIGUOUS
    STOP_BOUNDARY_UNSAFE STOP_EXCHANGE_REJECTED STOP_POLICY_UNVERIFIED
    STOP_PRICE_INVALID STOP_RECONCILIATION_FAILED STOP_RECOVERY_ATTEMPTS_EXHAUSTED
    STOP_STATUS_UNAVAILABLE STRATEGY_ENTRY_UNVERIFIED STRATEGY_EXIT_UNVERIFIED
    STRATEGY_EXIT_CONFIRMED STRATEGY_RETIRED_OR_UNREVIEWED TRADE_LOSS_RISK_LIMIT
    UNCONFIRMED_OWNED_POSITION_OR_ORDER UNKNOWN_POSITION_OR_MIGRATION_REQUIRED
    UNVERIFIED_POSITION_IDENTITY MARKET_OR_STRATEGY_UNAVAILABLE
    PENDING_CLOSE PENDING_ENTRY PENDING_STRATEGY_EXIT_RETRY_FAILED UNSPECIFIED
""".split())
# These versioned, public definitions come from the bot's strategy registry.
# A label carried in the response is untrusted text and is never forwarded.
_STRATEGY_LABELS = {
    "pilot-hourly-v1": "Pilotage horaire historique",
    "pilot-ema50-200-v1": "EMA 50/200 long/short avec stop ATR, D1",
    "sweep-ema50-200-ls-d1-nostop-v1": "EMA 50/200 long/short, D1",
    "sweep-mom180-lc-h4-v1": "Momentum 180 bougies long/cash, H4",
    "sweep-ema50-200-lc-d1-nostop-v1": "EMA 50/200 long/cash, D1",
    "sweep-rsi2-h4-v1": "Retour à la moyenne RSI 2, H4",
    "sweep-rsi14-h4-v1": "Retour à la moyenne RSI 14, H4",
    "sweep-sma200-lc-h4-v1": "SMA 200 long/cash, H4",
    "sweep-stochastic14-d1-v1": "Retour à la moyenne stochastique 14, D1",
    "sweep-vol20-60-mom20-d1-v1": "Momentum 20 filtré par la volatilité, D1",
}
_ASSET_NAMES = {
    "BTC": "Bitcoin", "xyz:NVDA": "NVIDIA", "xyz:GOLD": "Or", "xyz:SPCX": "SpaceX",
    "xyz:ANT": "Anthropic", "ZEC": "Zcash", "xyz:BRENTOIL": "Brent",
    "xyz:SP500": "S&P 500", "ETH": "Ethereum", "HYPE": "Hyperliquid HYPE",
    "SOL": "Solana", "xyz:XYZ100": "Nasdaq-100", "xyz:GOOGL": "Alphabet classe A",
    "xyz:SKHX": "SK Hynix",
}


def _object(value):
    return value if isinstance(value, dict) else {}


def _boolean(value):
    return value if type(value) is bool else None


def _count(value):
    return value if type(value) is int and 0 <= value <= 1_000_000_000 else None


def _age_ms(value):
    return value if type(value) is int and 0 <= value <= 3_155_760_000_000 else None


def _epoch_ms(value):
    return value if type(value) is int and 946_684_800_000 <= value < 4_102_444_800_000 else None


def _iso(value):
    if not isinstance(value, str) or not _ISO_INSTANT.fullmatch(value):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed.isoformat() if 2000 <= parsed.year <= 2099 else None


def _money(value):
    """Keep the received exact decimal digits in a JSON string."""
    if type(value) not in (str, int, float, Decimal):
        return None
    try:
        digits = str(value)
    except ValueError:
        return None
    if not _DECIMAL.fullmatch(digits):
        return None
    amount = Decimal(digits)
    if amount.adjusted() > 15 or amount.as_tuple().exponent < -30:
        return None
    return format(amount, "f")


def _coin(value):
    if isinstance(value, str) and _COIN.fullmatch(value) and not contains_secret(value):
        return value
    return None


def _strategy(value):
    if isinstance(value, str) and _STRATEGY.fullmatch(value) and not contains_secret(value):
        return value
    return None


def _enum(value, allowed):
    return value if isinstance(value, str) and value in allowed else None


def _fields(row, *, amounts=(), flags=(), dates=(), epochs=(), counts=()):
    return {
        **{key: _money(row.get(key)) for key in amounts},
        **{key: _boolean(row.get(key)) for key in flags},
        **{key: _iso(row.get(key)) for key in dates},
        **{key: _epoch_ms(row.get(key)) for key in epochs},
        **{key: _count(row.get(key)) for key in counts},
    }


def _list(raw, render, limit):
    if not isinstance(raw, list):
        return None
    return [result for row in raw[:limit] if isinstance(row, dict)
            and (result := render(row)) is not None]


def _indexed_rows(raw, render):
    return {row["coin"]: row for row in _list(raw, render, _MAX_ASSETS) or ()
            if row["coin"] is not None}


def _indexed_records(raw, render):
    if not isinstance(raw, dict):
        return {}
    return {coin: render(row, coin) for raw_coin, row in list(raw.items())[:_MAX_ASSETS]
            if (coin := _coin(raw_coin)) is not None and
            isinstance(row, dict) and ("coin" not in row or row.get("coin") == coin)}


def _position(row):
    side = _enum(row.get("side"), _SIDES)
    if side is None:
        return None
    return {
        "coin": _coin(row.get("coin")), "side": side, "strategy": _strategy(row.get("strategy")),
        "size": _money(row.get("size") if "size" in row else row.get("size_btc")),
        **_fields(row, amounts=("notional_usd", "entry_price", "unrealized_pnl_usd",
                                "stop_price_usd", "mark_price_usd"),
                  flags=("native_stop_required", "protection_confirmed")),
    }


def _closed_position(row, coin=None):
    side = _enum(row.get("side"), _SIDES)
    closed_at = _iso(row.get("closed_at"))
    if side is None or closed_at is None:
        return None
    return {
        "coin": _coin(row.get("coin")) or coin, "side": side, "closed_at": closed_at,
        "opened_at": _iso(row.get("opened_at")),
        "size": _money(row.get("size") if "size" in row else row.get("size_btc")),
        **_fields(row, amounts=("net_pnl_usd", "fees_usd")),
    }


def _economics(row, coin):
    return {
        **_fields(row, amounts=("fees_usd", "funding_usd", "realized_gross_usd", "realized_net_usd"),
                  flags=("complete_lifetime", "funding_history_ambiguous",
                         "historical_revision_detected", "closed_positions_limited"),
                  epochs=("observed_from_ms", "observed_to_ms")),
        "closed_positions": _list(row.get("closed_positions"), lambda record: _closed_position(record, coin),
                                  _MAX_HISTORY),
    }


def _signal(row, _coin_name):
    target = row.get("target_side")
    return {
        "time_ms": _epoch_ms(row.get("time_ms")),
        "strategy": _strategy(row.get("strategy")),
        "reason": _enum(row.get("reason"), _REASONS),
        "target_side": target if type(target) is int and target in (-1, 0, 1) else None,
    }


def _check(row):
    stamp = _iso(row.get("time"))
    if stamp is None:
        return None
    return {
        "coin": _coin(row.get("coin")), "time": stamp,
        "action": _enum(row.get("action"), _ACTIONS),
        "reason": _enum(row.get("reason"), _REASONS),
        "strategy": _strategy(row.get("strategy")),
    }


def _alert(row):
    coin = _coin(row.get("coin"))
    state = _enum(row.get("state"), _ALERTS)
    return {"coin": coin, "state": state} if coin and state else None


def _pocket(row):
    return {
        "coin": _coin(row.get("coin")), "strategy": _strategy(row.get("strategy")),
        "funding_status": _enum(row.get("funding_status"), ("green", "orange", "red")),
        "fees_scope": _enum(row.get("fees_scope"), ("LEGACY_AND_POCKET", "LEGACY_BTC", "SINCE_POCKET_OPENING")),
        "position_pnl_scope": _enum(row.get("position_pnl_scope"), ("POSITION_UNREALIZED", "POSITION_NET")),
        **_fields(row, amounts=("target_usdc", "contributed_usdc", "opening_equity_usdc",
                                "capital_usdc", "net_pnl_usdc", "observed_fees_usdc", "position_pnl_usdc"),
                  flags=("selected", "funded"),
                  dates=("fees_observed_at", "legacy_fees_observed_at", "pocket_fees_from", "position_pnl_at")),
    }


def _portfolio_asset(row):
    return {
        "coin": _coin(row.get("coin")),
        "market_kind": _enum(row.get("market_kind"), ("NATIVE_PERP", "HIP3_PERP")),
        **_fields(row, amounts=("max_notional_usd",), flags=("enabled", "history_available")),
    }


def _strategy_option(row):
    identifier = _strategy(row.get("id"))
    if identifier is None:
        return None
    return {
        "id": identifier, "label": _STRATEGY_LABELS.get(identifier),
        "frame": _enum(row.get("frame"), ("H1", "H4", "D1")),
        **_fields(row, flags=("native_stop", "selectable")),
    }


def _allowed_strategies(value):
    return [identifier for item in value[:64] if (identifier := _strategy(item))] if isinstance(value, list) else None


def _deposit(row):
    return _fields(row, amounts=("original_usdc", "remaining_usdc"), epochs=("time_ms",))


def _market(row):
    coin = _coin(row.get("coin"))
    kind = _enum(row.get("kind"), ("perp", "spot"))
    if coin is None or kind is None:
        return None
    return {"coin": coin, "kind": kind, "eligible": _boolean(row.get("eligible"))}


def _account_total_pnl(payload: dict, pocket: dict, observed_at: str | None) -> dict:
    """Mirror the dashboard header and preserve the source's exact decimals."""
    equity = _money(payload.get("equity_usd"))
    if pocket.get("mode") is not True:
        amount = _money(payload.get("net_pnl_usd")) if equity is not None else None
        return {"amount": amount, "currency": "USD",
                "observed_at": observed_at if amount is not None else None}

    valuation_at = _iso(pocket.get("valuation_at"))
    valuation_equity = pocket.get("valuation_equity_usdc")
    dated_mark = (valuation_at is not None and isinstance(valuation_equity, str)
                  and _money(valuation_equity) is not None)
    same_observation = (valuation_at is not None and observed_at is not None
                        and datetime.fromisoformat(valuation_at) == datetime.fromisoformat(observed_at))
    amount = None
    if (dated_mark or (same_observation and equity is not None)) and not pocket.get("unexplained_movement"):
        # A present null means that the carried BTC episode or another part
        # of the total was not reconciled. The older aggregate is distinct.
        amount = _money(pocket.get("display_net_pnl_usdc", pocket.get("net_pnl_usdc")))
    return {"amount": amount, "currency": "USDC",
            "observed_at": valuation_at if amount is not None else None,
            "scope": "all_pockets_excluding_deposits_and_withdrawals"}


def trading_details(payload: dict, markets: list | dict | None = None, *, pocket_revision: dict | None = None) -> dict:
    """Return fixed sections for the conversational read tool.

    Null means the source did not supply a usable value. Account observations
    remain readable beyond the dashboard's short freshness indicator. Monetary
    amounts are decimal strings, so routing them through JSON never rounds them.
    """
    entries = _object(payload.get("entries"))
    portfolio = _object(payload.get("portfolio_control"))
    strategy_control = _object(payload.get("strategy_control"))
    pocket = _object(payload.get("pocket_control"))
    pocket_revision = _object(pocket_revision)
    refresh = _object(pocket_revision.get("refresh_result"))
    availability = _object(payload.get("availability"))
    observed_at = _iso(payload.get("observed_at"))
    execution_mode = _enum(payload.get("execution_mode"), _MODES)
    position_rows = payload.get("open_positions")
    positions = _indexed_rows(position_rows, _position)
    position_list_observed = (
        isinstance(position_rows, list) and len(positions) == len(position_rows) and observed_at is not None
        and (execution_mode == "MULTI_ASSET_LIVE" or availability.get("open_positions") is True)
    )
    pockets = _indexed_rows(pocket.get("assets"), _pocket)
    portfolio_assets = _indexed_rows(portfolio.get("assets"), _portfolio_asset)
    economics = _indexed_records(payload.get("asset_economics"), _economics)
    signals = _indexed_records(payload.get("asset_signals"), _signal)
    raw_checks = _object(payload.get("pocket_checks"))
    checks = {coin: _list(rows, _check, _MAX_HISTORY)
              for raw_coin, rows in list(raw_checks.items())[:_MAX_ASSETS]
              if (coin := _coin(raw_coin)) is not None and isinstance(rows, list)}
    assets = sorted(positions.keys() | pockets.keys() | portfolio_assets.keys() | economics.keys()
                    | signals.keys() | checks.keys())
    return {
        "service": {
            "network": _enum(payload.get("network"), ("mainnet", "testnet")),
            "execution_mode": execution_mode, "observed_at": observed_at,
            "observation_age_ms": _age_ms(payload.get("observation_age_ms")),
            "monitor_interval_ms": _age_ms(payload.get("monitor_interval_ms")),
            **_fields(payload, flags=("service_up", "signatures_enabled", "execution_reconciliation_pending")),
            "entries_enabled": _boolean(entries.get("entries_enabled")),
            "entry_state_available": _boolean(entries.get("available")),
        },
        "account": {
            "total_net_pnl": _account_total_pnl(payload, pocket, observed_at),
            **_fields(payload, amounts=("equity_usd", "free_usdc", "gross_exposure_usd",
                                        "net_pnl_usd", "fees_usd", "observed_realized_net_usd", "observed_fees_usd"),
                      epochs=("observed_economics_since_ms",), flags=("history_complete_lifetime",),
                      counts=("observed_economics_assets_count", "observed_economics_assets_displayed")),
            "economics_scope": _enum(payload.get("economics_scope"), ("OBSERVED_WINDOW_ONLY",)),
        },
        "assets": {
            coin: {
                "name": _ASSET_NAMES.get(coin),
                "position_open": True if coin in positions else False if position_list_observed else None,
                "position": positions.get(coin), "economics": economics.get(coin), "pocket": pockets.get(coin),
                "signal": signals.get(coin), "checks": checks.get(coin),
                "portfolio_configuration": portfolio_assets.get(coin),
            }
            for coin in assets
        },
        "strategies": {
            "active": _strategy(payload.get("active_strategy")),
            "requested": _strategy(strategy_control.get("requested_strategy")),
            "global_selection_available": _boolean(strategy_control.get("available")),
            "retired_strategy_requires_selection": _boolean(strategy_control.get("retired_strategy_requires_selection")),
            "globally_allowed": _allowed_strategies(strategy_control.get("allowed_strategies")),
            "pocket_allowed": _allowed_strategies(pocket.get("allowed_strategies")),
            "options": _list(pocket.get("strategy_options"), _strategy_option, _MAX_ASSETS),
        },
        "pockets": {
            **_fields(payload, flags=("pocket_mode", "pockets_ready")),
            **_fields(pocket, amounts=("pending_usdc", "net_pnl_usdc", "display_net_pnl_usdc", "valuation_equity_usdc"),
                      flags=("unexplained_movement", "available", "refresh_available"),
                      dates=("valuation_at",), epochs=("deposit_observed_ms",),
                      counts=("revision", "surplus_generation")),
            "pending_deposits": _list(pocket.get("pending_deposits"), _deposit, _MAX_ASSETS),
            "latest_deposit_observed_ms": _epoch_ms(pocket_revision.get("deposit_observed_ms")),
            "refresh": ({
                "status": _enum(refresh.get("status"), ("waiting", "done", "rate_limited", "unavailable")),
                **_fields(refresh, epochs=("requested_ms", "retry_at_ms")),
            } if refresh else None),
        },
        "portfolio": {
            "execution_mode": _enum(portfolio.get("execution_mode"), _MODES),
            "error": _enum(portfolio.get("error"), ("PORTFOLIO_STATE_INVALID", "portfolio_unavailable")),
            "warning": _enum(portfolio.get("warning"), ("EQUITY_UNAVAILABLE", "SUM_CAPS_EXCEEDS_EQUITY")),
            "rest_quota_warning": _enum(portfolio.get("rest_quota_warning"), ("REST_SIGNAL_CAPACITY_RISK",)),
            **_fields(portfolio, amounts=("total_enabled_caps_usd", "account_equity_usd"),
                      flags=("available", "live_multi_asset_enabled", "warning_blocks_configuration",
                             "rest_quota_warning_blocks_configuration"),
                      counts=("rest_quota_enabled_assets", "rest_quota_warning_threshold")),
        },
        "closed_positions": _list(payload.get("closed_positions"), _closed_position, _MAX_HISTORY),
        "recent_checks": _list(payload.get("hourly_checks"), _check, _MAX_HISTORY),
        "protection_alerts": _list(payload.get("protection_alerts"), _alert, 256),
        "market_catalog": _list(markets.get("markets") if isinstance(markets, dict) else markets, _market, _MAX_ASSETS),
    }
