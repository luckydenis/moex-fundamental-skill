"""MOEX ISS API client (public, no API key).

ISS returns JSON blocks shaped as ``{"columns": [...], "data": [[...], ...]}``.
This module turns those blocks into lists of dictionaries and exposes the
endpoints the skill needs.
"""

from __future__ import annotations

import json
from typing import Any

from . import http

BASE = "https://iss.moex.com/iss"
TQBR = "stock/markets/shares/boards/TQBR"

# Column selections keep payloads small and field names stable.
_QUOTE_COLUMNS = (
    "securities.columns=SECID,SHORTNAME,ISSUESIZE,PREVPRICE,FACEVALUE,DECIMALS"
    "&marketdata.columns=SECID,LAST,LCURRENTPRICE"
)


def _load_json(url: str, offline_dir: str | None = None) -> Any:
    return json.loads(http.get(url, offline_dir=offline_dir).decode("utf-8"))


def _records(block: dict) -> list[dict]:
    """Convert an ISS block (columns + data) into a list of dict rows."""
    columns = block.get("columns", [])
    rows = block.get("data", []) or []
    return [dict(zip(columns, row)) for row in rows]


def _block(data: Any, name: str) -> dict | None:
    """Return the named block from an ISS response (dict or extended list)."""
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict) and item.get("name") == name:
                return item
        return None
    block = data.get(name) if isinstance(data, dict) else None
    return block if isinstance(block, dict) else None


def security(ticker: str, offline_dir: str | None = None) -> dict:
    """Return security reference data (name, ISIN, etc.) for a ticker."""
    url = f"{BASE}/securities/{ticker}.json?iss.meta=off"
    data = _load_json(url, offline_dir)
    desc = _block(data, "description")
    meta: dict[str, Any] = {}
    if desc:
        for row in _records(desc):
            meta[row.get("name")] = row.get("value")
    return meta


def quote(ticker: str, offline_dir: str | None = None) -> dict:
    """Return the latest quote plus issue size for a TQBR share."""
    url = f"{BASE}/engines/{TQBR}/securities/{ticker}.json?iss.meta=off&{_QUOTE_COLUMNS}"
    data = _load_json(url, offline_dir)
    result: dict[str, Any] = {}
    for name in ("securities", "marketdata"):
        block = _block(data, name)
        if block:
            rows = _records(block)
            if rows:
                result.update(rows[0])
    return result


def candles(
    ticker: str,
    date_from: str,
    date_till: str,
    interval: int = 24,
    offline_dir: str | None = None,
) -> list[dict]:
    """Return daily (or other interval) candles for a ticker."""
    url = (
        f"{BASE}/engines/{TQBR}/securities/{ticker}/candles.json"
        f"?from={date_from}&till={date_till}&interval={interval}&iss.meta=off"
    )
    data = _load_json(url, offline_dir)
    block = _block(data, "candles")
    return _records(block) if block else []


def share_list(offline_dir: str | None = None) -> list[dict]:
    """Return the list of TQBR shares with issue size and previous close."""
    url = (
        f"{BASE}/engines/{TQBR}/securities.json?iss.meta=off"
        "&securities.columns=SECID,SHORTNAME,ISSUESIZE,PREVPRICE"
    )
    data = _load_json(url, offline_dir)
    block = _block(data, "securities")
    return _records(block) if block else []
