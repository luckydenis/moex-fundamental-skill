"""Smart-lab.ru scraping: fundamental multipliers and dividend history.

Smart-lab renders its fundamental table as plain HTML (no JavaScript required),
so a small regex-based parser is enough and keeps the skill dependency-free.
The page contains two tables — one for non-financial companies (EV/EBITDA,
P/S, debt/EBITDA) and one for banks (RoE, RoA, net interest margin). Both are
parsed into a single normalized record schema.
"""

from __future__ import annotations

import re

from . import http
from .util import parse_number, strip_tags

FUNDAMENTAL_URL = "https://smart-lab.ru/q/shares_fundamental/"


# ``order_by_*`` href slug -> canonical field name.
_ORDER_MAP = {
    "short_name": "name",
    "sec_id": "ticker",
    "market_cap": "market_cap",
    "ev": "ev",
    "revenue": "revenue",
    "net_income": "net_income",
    "net_operating_income": "net_operating_income",
    "div_yield": "div_yield",
    "div_yield_priv": "div_yield_pref",
    "div_payout_ratio": "div_payout",
    "p_e": "pe",
    "p_s": "ps",
    "p_b": "pb",
    "p_bv": "pb",
    "ev_ebitda": "ev_ebitda",
    "ebitda_margin": "ebitda_margin",
    "debt_ebitda": "debt_ebitda",
    "roe": "roe",
    "roa": "roa",
    "net_intertest_margin": "net_interest_margin",
}

_NUMERIC_FIELDS = {
    "market_cap", "ev", "revenue", "net_income", "net_operating_income",
    "div_yield", "div_yield_pref", "div_payout", "pe", "ps", "pb",
    "ev_ebitda", "ebitda_margin", "debt_ebitda", "roe", "roa",
    "net_interest_margin",
}

_TEXT_FIELDS = {"name", "ticker", "report"}

_TABLE_RE = re.compile(r"<table\b.*?</table>", re.S)
_TR_RE = re.compile(r"<tr\b.*?</tr>", re.S)
_TH_RE = re.compile(r"<th\b.*?</th>", re.S)
_TD_RE = re.compile(r"<td\b.*?</td>", re.S)
_HREF_RE = re.compile(r'href="([^"]+)"')
_FORUM_RE = re.compile(r"/forum/([A-Za-z0-9_.-]+)")


def _th_key(th_html: str) -> str | None:
    """Map a table-header cell to a canonical field name, or None to skip."""
    class_match = re.search(r'class="([^"]*)"', th_html)
    if class_match and "chartrow" in class_match.group(1):
        return None  # chart-icon spacer columns

    href_match = _HREF_RE.search(th_html)
    if href_match:
        order_match = re.search(r"order_by_([a-z_]+)/", href_match.group(1))
        if order_match:
            return _ORDER_MAP.get(order_match.group(1))

    text = strip_tags(th_html)
    if text == "№":
        return "rank"
    if text == "Тикер":
        return "ticker"
    if text == "Название":
        return "name"
    if text == "отчет":
        return "report"
    return None


def _parse_table(table_html: str) -> list[dict]:
    keys: list[str | None] | None = None
    rows: list[dict] = []
    for tr in _TR_RE.findall(table_html):
        ths = _TH_RE.findall(tr)
        if ths:
            keys = [_th_key(th) for th in ths]
            continue
        tds = _TD_RE.findall(tr)
        if not tds or keys is None:
            continue

        cells = [strip_tags(td) for td in tds]
        record: dict = {}
        for key, cell in zip(keys, cells):
            if key is not None:
                record[key] = cell

        ticker = (record.get("ticker") or "").strip()
        if not ticker:
            # Some rows (e.g. non-listed issuers) leave the ticker cell empty;
            # recover it from the /forum/{ticker} link in the name cell.
            for td in tds:
                match = _FORUM_RE.search(td)
                if match:
                    ticker = match.group(1)
                    record["ticker"] = ticker
                    break
        if not ticker:
            continue  # not a tradable MOEX equity

        for field in _NUMERIC_FIELDS:
            record[field] = parse_number(record.get(field))
        record["rank"] = parse_number(record.get("rank"))
        rows.append(record)
    return rows


def parse_fundamental_page(html: str) -> list[dict]:
    """Parse the Smart-lab fundamental page into normalized company records."""
    records: list[dict] = []
    seen: set[str] = set()
    for table in _TABLE_RE.findall(html):
        for record in _parse_table(table):
            ticker = record.get("ticker")
            if not ticker or ticker in seen:
                continue
            seen.add(ticker)
            records.append(record)
    return records


def fetch_fundamentals(offline_dir: str | None = None) -> list[dict]:
    """Fetch and parse the Smart-lab fundamentals table."""
    html = http.get(FUNDAMENTAL_URL, offline_dir=offline_dir).decode("utf-8", "replace")
    return parse_fundamental_page(html)


# --- Dividend history -------------------------------------------------------

# Header text (normalized: lowercase, no punctuation/whitespace) -> field.
_DIV_HEADER_MAP = {
    "тикер": "ticker",
    "датаt1": "t1",
    "датаотсечки": "cutoff",
    "период": "period",
    "дивиденд": "dividend",
    "ценаакции": "price",
    "дивдоходность": "yield",
}


def _normalize_header(text: str) -> str:
    return re.sub(r"[^а-яa-z0-9]", "", strip_tags(text).lower())


def parse_dividend_page(html: str) -> list[dict]:
    """Parse a Smart-lab ``/q/{ticker}/dividend/`` page into dividend records."""
    records: list[dict] = []
    for table in _TABLE_RE.findall(html):
        if "дивиденд" not in table:
            continue
        keys: list[str | None] | None = None
        for tr in _TR_RE.findall(table):
            ths = _TH_RE.findall(tr)
            if ths:
                keys = [_DIV_HEADER_MAP.get(_normalize_header(th)) for th in ths]
                continue
            tds = _TD_RE.findall(tr)
            if not tds or keys is None:
                continue
            cells = [strip_tags(td) for td in tds]
            record: dict = {}
            for key, cell in zip(keys, cells):
                if key is not None:
                    record[key] = cell
            if not record.get("ticker"):
                continue
            record["dividend"] = parse_number(record.get("dividend"))
            record["price"] = parse_number(record.get("price"))
            record["yield"] = parse_number(record.get("yield"))
            records.append(record)
    return records


def fetch_dividends(ticker: str, offline_dir: str | None = None) -> list[dict]:
    """Fetch and parse a ticker's dividend history from Smart-lab."""
    url = f"https://smart-lab.ru/q/{ticker}/dividend/"
    html = http.get(url, offline_dir=offline_dir).decode("utf-8", "replace")
    return parse_dividend_page(html)
