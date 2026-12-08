"""Command-line interface: ``python -m moex_fundamentals <command>``.

Commands:
  screen    screen the whole market by fundamentals
  analyze   deep-dive a single ticker
  history   price-history statistics for a ticker
  list      list all TQBR shares

Set ``MOEX_OFFLINE_DIR`` (or pass ``--offline-dir``) to read pre-fetched
fixtures instead of the network — used by the test suite.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta

from . import iss, metrics, report, screen as screening, smartlab

# Default history window: ~2 calendar years is enough for 52-week and trailing
# 12-month figures and stays under the 500-candle ISS page size.
DEFAULT_HISTORY_DAYS = 600


def _default_window() -> tuple[str, str]:
    today = date.today()
    return (today - timedelta(days=DEFAULT_HISTORY_DAYS)).isoformat(), today.isoformat()

_FILTER_OPTIONS = [
    ("--min-pe", "min_pe", float),
    ("--max-pe", "max_pe", float),
    ("--min-pb", "min_pb", float),
    ("--max-pb", "max_pb", float),
    ("--min-ps", "min_ps", float),
    ("--max-ps", "max_ps", float),
    ("--min-ev-ebitda", "min_ev_ebitda", float),
    ("--max-ev-ebitda", "max_ev_ebitda", float),
    ("--min-roe", "min_roe", float),
    ("--max-roe", "max_roe", float),
    ("--min-roa", "min_roa", float),
    ("--max-roa", "max_roa", float),
    ("--min-div-yield", "min_div_yield", float),
    ("--max-div-yield", "max_div_yield", float),
    ("--min-market-cap", "min_market_cap", float),
    ("--max-market-cap", "max_market_cap", float),
    ("--min-ebitda-margin", "min_ebitda_margin", float),
    ("--max-ebitda-margin", "max_ebitda_margin", float),
    ("--max-debt-ebitda", "max_debt_ebitda", float),
]

_SCREEN_COLUMNS = [
    ("ticker", "Тикер"),
    ("name", "Название"),
    ("market_cap", "Кап., млрд ₽"),
    ("pe", "P/E"),
    ("pb", "P/B"),
    ("ev_ebitda", "EV/EBITDA"),
    ("roe", "ROE %"),
    ("div_yield", "ДД %"),
    ("report", "Отчёт"),
]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="moex_fundamentals",
        description="Фундаментальный анализ акций Московской биржи (ISS + Smart-lab).",
    )
    parser.add_argument(
        "--offline-dir",
        default=os.environ.get("MOEX_OFFLINE_DIR"),
        help="Каталог с заранее скачанными фикстурами (офлайн-режим).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    screen = sub.add_parser("screen", help="скрининг рынка по мультипликаторам")
    for flag, dest, kind in _FILTER_OPTIONS:
        screen.add_argument(flag, dest=dest, type=kind)
    screen.add_argument("--sort", default="market_cap", choices=screening.SORTABLE_FIELDS)
    screen.add_argument("--asc", action="store_true", help="по возрастанию")
    screen.add_argument("--top", type=int, default=30)
    screen.add_argument("--format", choices=["text", "json", "csv"], default="text")

    analyze = sub.add_parser("analyze", help="разбор одной бумаги")
    analyze.add_argument("ticker")
    analyze.add_argument("--from", dest="date_from", default=None)
    analyze.add_argument("--till", dest="date_till", default=None)
    analyze.add_argument("--format", choices=["text", "json"], default="text")

    history = sub.add_parser("history", help="статистика цен по истории")
    history.add_argument("ticker")
    history.add_argument("--from", dest="date_from", default=None)
    history.add_argument("--till", dest="date_till", default=None)
    history.add_argument("--format", choices=["text", "json"], default="text")

    lst = sub.add_parser("list", help="список акций TQBR")
    lst.add_argument("--top", type=int, default=None)
    lst.add_argument("--format", choices=["text", "json", "csv"], default="text")

    return parser


def _print(records, output_format: str, columns=None) -> None:
    columns = columns or []
    if output_format == "json":
        print(report.render_json(records))
    elif output_format == "csv":
        print(report.render_csv(records))
    else:
        headers = [label for _, label in columns]
        print(report.format_table(headers, _rows(records, columns)))


def _rows(records, columns) -> list[list[str]]:
    rows = []
    for record in records:
        row = []
        for field, _ in columns:
            value = record.get(field)
            if field in ("market_cap",):
                row.append(report.fmt(value, 0))
            elif field in ("pe", "ev_ebitda", "debt_ebitda"):
                row.append(report.fmt(value, 1))
            elif field in ("pb", "roa"):
                row.append(report.fmt(value, 2))
            elif field in ("roe", "div_yield", "div_yield_pref", "ebitda_margin", "div_payout", "net_interest_margin"):
                row.append(report.fmt(value, 1))
            else:
                row.append(str(value) if value is not None else "—")
        rows.append(row)
    return rows


def _run_screen(args) -> None:
    records = smartlab.fetch_fundamentals(offline_dir=args.offline_dir)
    filters = {dest: getattr(args, dest) for _, dest, _ in _FILTER_OPTIONS if getattr(args, dest) is not None}
    result = screening.screen(
        records,
        sort_by=args.sort,
        desc=not args.asc,
        top=args.top,
        **filters,
    )
    _print(result, args.format, _SCREEN_COLUMNS)


def _run_analyze(args) -> None:
    ticker = args.ticker.upper()
    records = smartlab.fetch_fundamentals(offline_dir=args.offline_dir)
    by_ticker = metrics.fundamentals_by_ticker(records)
    record = by_ticker.get(ticker)
    if record is None:
        print(f"Тикер {ticker} не найден в фундаментальных данных Smart-lab.", file=sys.stderr)
        sys.exit(1)

    quote = iss.quote(ticker, offline_dir=args.offline_dir)
    price = quote.get("LAST") or quote.get("LCURRENTPRICE") or quote.get("PREVPRICE")
    issuesize = quote.get("ISSUESIZE")

    date_from, date_till = args.date_from or "", args.date_till or ""
    if not date_from or not date_till:
        default_from, default_till = _default_window()
        date_from = date_from or default_from
        date_till = date_till or default_till
    candles = iss.candles(ticker, date_from, date_till, offline_dir=args.offline_dir)
    stats = metrics.historical_stats(candles)

    dividends = smartlab.fetch_dividends(ticker, offline_dir=args.offline_dir)
    ttm_yield = metrics.trailing_dividend_yield(dividends, price, ticker=ticker)

    cap_rub = metrics.market_cap_rub(issuesize, price)
    extra = {
        "price": price,
        "market_cap_bln": metrics.to_billions(cap_rub),
        "high_52w": stats.get("high_52w"),
        "low_52w": stats.get("low_52w"),
        "return_1m_pct": stats.get("return_1m_pct"),
        "return_3m_pct": stats.get("return_3m_pct"),
        "return_12m_pct": stats.get("return_12m_pct"),
        "avg_volume_21d": stats.get("avg_volume_21d"),
        "ttm_dividend_yield": ttm_yield,
    }

    if args.format == "json":
        merged = dict(record)
        merged.update(extra)
        print(report.render_json(merged))
    else:
        print(report.company_summary(record, extra))
        if ttm_yield is not None:
            print(f"Дивидендная доходность (12 мес, по истории): {report.fmt(ttm_yield, 1)}%")
        if stats.get("avg_volume_21d"):
            print(f"Средний объём за 21 день: {report.fmt(stats['avg_volume_21d'], 0)} лотов")


def _run_history(args) -> None:
    ticker = args.ticker.upper()
    date_from, date_till = args.date_from or "", args.date_till or ""
    if not date_from or not date_till:
        default_from, default_till = _default_window()
        date_from = date_from or default_from
        date_till = date_till or default_till
    candles = iss.candles(ticker, date_from, date_till, offline_dir=args.offline_dir)
    stats = metrics.historical_stats(candles)
    if args.format == "json":
        print(report.render_json({"ticker": ticker, **stats, "candles": len(candles)}))
    else:
        print(f"{ticker}: свечей {len(candles)}")
        print(f"  Последняя цена: {report.fmt(stats.get('last_close'), 2)} ₽")
        print(f"  52 недели: {report.fmt(stats.get('low_52w'), 2)} – {report.fmt(stats.get('high_52w'), 2)} ₽")
        print(
            f"  Доходность: 1м {report.fmt(stats.get('return_1m_pct'), 1)}%  "
            f"3м {report.fmt(stats.get('return_3m_pct'), 1)}%  "
            f"12м {report.fmt(stats.get('return_12m_pct'), 1)}%"
        )


def _run_list(args) -> None:
    shares = iss.share_list(offline_dir=args.offline_dir)
    if args.top:
        shares = shares[: args.top]
    columns = [
        ("SECID", "Тикер"),
        ("SHORTNAME", "Название"),
        ("PREVPRICE", "Цена, ₽"),
        ("ISSUESIZE", "Акций в выпуске"),
    ]
    _print(shares, args.format, columns)


def main(argv=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "screen":
            _run_screen(args)
        elif args.command == "analyze":
            _run_analyze(args)
        elif args.command == "history":
            _run_history(args)
        elif args.command == "list":
            _run_list(args)
    except Exception as exc:  # surface a clean message to the agent/user
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
