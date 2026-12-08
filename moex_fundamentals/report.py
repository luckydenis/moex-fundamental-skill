"""Formatting: human-readable text tables and JSON/CSV rendering."""

from __future__ import annotations

import csv
import io
import json


def fmt(value, digits: int = 2, suffix: str = "") -> str:
    """Format a number for display; ``None`` renders as an em dash."""
    if value is None:
        return "—"
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    text = f"{number:,.{digits}f}"
    return f"{text}{suffix}"


def format_table(headers: list[str], rows: list[list[str]]) -> str:
    """Render a fixed-width, pipe-separated text table."""
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def render_row(cells):
        return " | ".join(c.ljust(widths[i]) for i, c in enumerate(cells))

    lines = [render_row(headers), "-+-".join("-" * w for w in widths)]
    lines += [render_row(row) for row in rows]
    return "\n".join(lines)


def company_summary(record: dict, extra: dict | None = None) -> str:
    """Render a one-company fundamental summary as text."""
    extra = extra or {}
    lines = [
        f"{record.get('name') or '—'} ({record.get('ticker') or '—'})",
        f"Отчётность: {record.get('report') or '—'}",
        "",
        f"Капитализация: {fmt(record.get('market_cap'), 0)} млрд ₽"
        + (f"  (ISS: {fmt(extra.get('market_cap_bln'), 0)} млрд ₽)" if extra.get("market_cap_bln") else ""),
        f"Цена: {fmt(extra.get('price'), 2)} ₽"
        + (f"  52н: {fmt(extra.get('low_52w'), 2)}–{fmt(extra.get('high_52w'), 2)}" if extra.get("high_52w") else ""),
        "",
        "Мультипликаторы:",
        f"  P/E {fmt(record.get('pe'), 1)}   P/S {fmt(record.get('ps'), 1)}   P/B {fmt(record.get('pb'), 2)}   EV/EBITDA {fmt(record.get('ev_ebitda'), 1)}",
        f"  ROE {fmt(record.get('roe'), 1)}%   ROA {fmt(record.get('roa'), 2)}%   Рент.EBITDA {fmt(record.get('ebitda_margin'), 0)}%   долг/EBITDA {fmt(record.get('debt_ebitda'), 1)}",
        "",
        f"Дивиденды: ао {fmt(record.get('div_yield'), 1)}%   ап {fmt(record.get('div_yield_pref'), 1)}%   ДД/ЧП {fmt(record.get('div_payout'), 0)}%",
        f"Выручка: {fmt(record.get('revenue'), 0)} млрд ₽   Чистая прибыль: {fmt(record.get('net_income'), 1)} млрд ₽",
    ]
    if extra.get("return_12m_pct") is not None:
        lines += [
            "",
            f"Динамика: 1м {fmt(extra.get('return_1m_pct'), 1)}%   3м {fmt(extra.get('return_3m_pct'), 1)}%   12м {fmt(extra.get('return_12m_pct'), 1)}%",
        ]
    return "\n".join(lines)


def render_json(records) -> str:
    return json.dumps(records, ensure_ascii=False, indent=2, default=str)


def render_csv(records) -> str:
    if not records:
        return ""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(records[0].keys()))
    writer.writeheader()
    writer.writerows(records)
    return output.getvalue()
