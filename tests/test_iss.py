"""Tests for the MOEX ISS client against real snapshots."""

import unittest

from . import common


class TestQuote(unittest.TestCase):
    def test_sber_quote(self):
        quote = common.load_quote("SBER")
        self.assertEqual(quote["SECID"], "SBER")
        self.assertGreater(quote["ISSUESIZE"], 0)
        price = quote.get("LAST") or quote.get("LCURRENTPRICE") or quote.get("PREVPRICE")
        self.assertGreater(price, 0)


class TestCandles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sber = common.load_candles("SBER")
        cls.lkoh = common.load_candles("LKOH")

    def test_expected_row_count(self):
        # Two full trading years of daily candles (2022–2023).
        self.assertGreaterEqual(len(self.sber), 480)
        self.assertGreaterEqual(len(self.lkoh), 480)

    def test_schema(self):
        first = self.sber[0]
        for key in ("open", "close", "high", "low", "value", "volume", "begin", "end"):
            self.assertIn(key, first)

    def test_ordered_ascending(self):
        begins = [c["begin"] for c in self.sber]
        self.assertEqual(begins, sorted(begins))

    def test_historical_close_sber(self):
        by_date = {c["begin"][:10]: c for c in self.sber}
        self.assertAlmostEqual(by_date["2022-01-03"]["close"], 305.47, places=2)
        self.assertAlmostEqual(by_date["2023-12-29"]["close"], 270.82, places=2)

    def test_historical_close_lkoh(self):
        by_date = {c["begin"][:10]: c for c in self.lkoh}
        self.assertAlmostEqual(by_date["2023-12-29"]["close"], 6739.0, places=0)


class TestShareList(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shares = common.load_share_list()

    def test_has_hundreds_of_shares(self):
        self.assertGreater(len(self.shares), 400)

    def test_contains_major_tickers(self):
        tickers = {s["SECID"] for s in self.shares}
        for ticker in ("SBER", "LKOH", "GAZP"):
            self.assertIn(ticker, tickers)

    def test_issuesize_positive(self):
        sber = next(s for s in self.shares if s["SECID"] == "SBER")
        self.assertGreater(sber["ISSUESIZE"], 0)


if __name__ == "__main__":
    unittest.main()
