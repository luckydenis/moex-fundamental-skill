"""Tests for computed metrics (market cap, returns, dividend yield)."""

import unittest

from moex_fundamentals import metrics

from . import common


class TestMarketCap(unittest.TestCase):
    def test_market_cap_rub(self):
        quote = common.load_quote("SBER")
        price = quote.get("LAST") or quote.get("LCURRENTPRICE") or quote.get("PREVPRICE")
        cap = metrics.market_cap_rub(quote["ISSUESIZE"], price)
        self.assertGreater(cap, 5e12)  # Sberbank is a multi-trillion-ruble company
        self.assertLess(cap, 8e12)

    def test_to_billions(self):
        self.assertAlmostEqual(metrics.to_billions(5_000_000_000), 5.0, places=6)
        self.assertIsNone(metrics.to_billions(None))


class TestHistoricalStats(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stats = metrics.historical_stats(common.load_candles("SBER"))

    def test_known_values(self):
        self.assertAlmostEqual(self.stats["last_close"], 270.82, places=2)
        self.assertAlmostEqual(self.stats["high_52w"], 289.0, places=0)
        self.assertAlmostEqual(self.stats["low_52w"], 140.54, places=2)

    def test_returns(self):
        self.assertAlmostEqual(self.stats["return_1m_pct"], -2.41, places=1)
        self.assertAlmostEqual(self.stats["return_12m_pct"], 91.49, places=1)

    def test_high_at_least_low(self):
        self.assertGreaterEqual(self.stats["high_52w"], self.stats["low_52w"])

    def test_average_volume_positive(self):
        self.assertGreater(self.stats["avg_volume_21d"], 0)

    def test_empty_candles(self):
        self.assertEqual(metrics.historical_stats([]), {})


class TestTrailingDividendYield(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dividends = common.load_dividends("SBER")
        quote = common.load_quote("SBER")
        cls.price = quote.get("LAST") or quote.get("LCURRENTPRICE") or quote.get("PREVPRICE")

    def test_yield(self):
        yield_ = metrics.trailing_dividend_yield(self.dividends, self.price, ticker="SBER")
        self.assertAlmostEqual(yield_, 13.51, places=1)

    def test_excludes_preferred_shares(self):
        # SBER and SBERP paid equal amounts in the trailing window, so the
        # unfiltered sum is exactly double the SBER-only sum.
        unfiltered = metrics.trailing_dividend_yield(self.dividends, self.price)
        only_sber = metrics.trailing_dividend_yield(self.dividends, self.price, ticker="SBER")
        self.assertAlmostEqual(unfiltered, only_sber * 2, places=2)

    def test_none_when_no_match(self):
        self.assertIsNone(
            metrics.trailing_dividend_yield(self.dividends, self.price, ticker="NOTEXIST")
        )

    def test_none_without_price(self):
        self.assertIsNone(metrics.trailing_dividend_yield(self.dividends, None, ticker="SBER"))


class TestIndexing(unittest.TestCase):
    def test_by_ticker(self):
        records = common.load_fundamentals()
        by = metrics.fundamentals_by_ticker(records)
        self.assertEqual(by["SBER"]["name"], "Сбербанк")
        self.assertEqual(by["LKOH"]["ticker"], "LKOH")  # keys are upper-cased


if __name__ == "__main__":
    unittest.main()
