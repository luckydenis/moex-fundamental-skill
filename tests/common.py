"""Shared test helpers: fixture location and offline loaders."""

from __future__ import annotations

import os

FIXTURES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "fixtures"))

# Fixed historical window used by the candle fixtures.
HISTORY_FROM = "2022-01-01"
HISTORY_TILL = "2023-12-31"


def load_fundamentals():
    from moex_fundamentals import smartlab

    return smartlab.fetch_fundamentals(offline_dir=FIXTURES_DIR)


def load_fundamental_html() -> str:
    from moex_fundamentals import http, smartlab

    return http.get(smartlab.FUNDAMENTAL_URL, offline_dir=FIXTURES_DIR).decode("utf-8", "replace")


def load_dividends(ticker: str):
    from moex_fundamentals import smartlab

    return smartlab.fetch_dividends(ticker, offline_dir=FIXTURES_DIR)


def load_dividend_html(ticker: str) -> str:
    from moex_fundamentals import http

    return http.get(
        f"https://smart-lab.ru/q/{ticker}/dividend/", offline_dir=FIXTURES_DIR
    ).decode("utf-8", "replace")


def load_quote(ticker: str):
    from moex_fundamentals import iss

    return iss.quote(ticker, offline_dir=FIXTURES_DIR)


def load_candles(ticker: str):
    from moex_fundamentals import iss

    return iss.candles(ticker, HISTORY_FROM, HISTORY_TILL, offline_dir=FIXTURES_DIR)


def load_share_list():
    from moex_fundamentals import iss

    return iss.share_list(offline_dir=FIXTURES_DIR)
