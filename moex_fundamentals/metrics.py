"""Computation of valuation and historical metrics from fetched data."""

from __future__ import annotations

from datetime import date, timedelta

from .util import parse_date_ru

TRADING_DAYS_PER_YEAR = 252


def market_cap_rub(issuesize, price) -> float | None:
    """Market capitalization in rubles = number of shares x price."""
    if issuesize is None or price is None:
        return None
    try:
        return float(issuesize) * float(price)
    except (TypeError, ValueError):
        return None


def to_billions(value: float | None) -> float | None:
    return None if value is None else value / 1_000_000_000


def historical_stats(candles: list[dict]) -> dict:
    """Derive simple historical statistics from daily candles.

    Candles are assumed to be ordered by time (ISS returns them ascending).
    Returns last close, 52-week high/low, trailing returns and average volume.
    """
    if not candles:
        return {}
    closes = [float(c["close"]) for c in candles if c.get("close") is not None]
    if not closes:
        return {}

    last = closes[-1]
    window = candles[-TRADING_DAYS_PER_YEAR:]
    high52 = max(float(c["high"]) for c in window if c.get("high") is not None)
    low52 = min(float(c["low"]) for c in window if c.get("low") is not None)

    def trailing_return(days: int) -> float | None:
        if len(closes) <= days:
            return None
        base = closes[-days - 1]
        if not base:
            return None
        return (last / base - 1) * 100

    recent = candles[-21:]
    volumes = [float(c["volume"]) for c in recent if c.get("volume") is not None]
    avg_volume = sum(volumes) / len(volumes) if volumes else None

    return {
        "last_close": last,
        "high_52w": high52,
        "low_52w": low52,
        "return_1m_pct": trailing_return(21),
        "return_3m_pct": trailing_return(63),
        "return_12m_pct": trailing_return(TRADING_DAYS_PER_YEAR),
        "avg_volume_21d": avg_volume,
    }


def trailing_dividend_yield(
    dividends: list[dict],
    price: float | None,
    ticker: str | None = None,
    as_of: date | None = None,
    window_days: int = 365,
) -> float | None:
    """Sum of dividends over the trailing ``window_days`` divided by price.

    Only records whose ticker matches ``ticker`` (when given) are counted,
    which excludes preferred-share rows (e.g. SBERP) when analysing SBER.
    """
    if not price:
        return None
    as_of = as_of or date.today()
    cutoff = as_of - timedelta(days=window_days)
    total = 0.0
    found = False
    for row in dividends:
        if ticker and (row.get("ticker") or "").strip() != ticker:
            continue
        row_date = parse_date_ru(row.get("cutoff") or "")
        if row_date is None or row_date < cutoff or row_date > as_of:
            continue
        value = row.get("dividend")
        if value is None:
            continue
        total += float(value)
        found = True
    if not found:
        return None
    return total / float(price) * 100


def fundamentals_by_ticker(records: list[dict]) -> dict[str, dict]:
    """Index fundamental records by ticker (case-insensitive)."""
    return {(r.get("ticker") or "").upper(): r for r in records}
