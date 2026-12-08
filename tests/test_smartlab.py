"""Tests for the Smart-lab parsers against real snapshots."""

import unittest

from moex_fundamentals import metrics, smartlab

from . import common


class TestFundamentalPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = smartlab.parse_fundamental_page(common.load_fundamental_html())
        cls.by = metrics.fundamentals_by_ticker(cls.records)

    def test_parses_many_records(self):
        self.assertGreater(len(self.records), 150)

    def test_no_duplicate_tickers(self):
        tickers = [r["ticker"] for r in self.records]
        self.assertEqual(len(tickers), len(set(tickers)))

    def test_all_records_have_ticker(self):
        self.assertTrue(all(r.get("ticker") for r in self.records))

    def test_bank_record(self):
        sber = self.by["SBER"]
        self.assertEqual(sber["name"], "Сбербанк")
        self.assertAlmostEqual(sber["pe"], 3.7, places=1)
        self.assertAlmostEqual(sber["pb"], 0.75, places=2)
        self.assertAlmostEqual(sber["roe"], 22.7, places=1)
        self.assertAlmostEqual(sber["div_yield"], 13.5, places=1)
        # Banks have no EV/EBITDA or EBITDA margin in Smart-lab.
        self.assertIsNone(sber["ev_ebitda"])
        self.assertIsNone(sber["ebitda_margin"])

    def test_non_bank_record(self):
        lkoh = self.by["LKOH"]
        self.assertEqual(lkoh["name"], "Лукойл")
        self.assertAlmostEqual(lkoh["ev_ebitda"], 4.2, places=1)
        self.assertAlmostEqual(lkoh["ebitda_margin"], 24.0, places=1)
        self.assertAlmostEqual(lkoh["pe"], 43.3, places=1)
        # Non-banks have no RoE/RoA in this table.
        self.assertIsNone(lkoh["roe"])
        self.assertIsNone(lkoh["roa"])

    def test_market_cap_is_numeric(self):
        for ticker in ("SBER", "GAZP", "LKOH", "GMKN"):
            record = self.by[ticker]
            self.assertIsInstance(record["market_cap"], float)
            self.assertGreater(record["market_cap"], 0)


class TestDividendPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dividends = smartlab.parse_dividend_page(common.load_dividend_html("SBER"))

    def test_parses_history(self):
        self.assertGreater(len(self.dividends), 5)

    def test_fields(self):
        first = self.dividends[0]
        self.assertEqual(first["ticker"], "SBER")
        self.assertAlmostEqual(first["dividend"], 37.64, places=2)
        self.assertAlmostEqual(first["yield"], 13.6, places=1)
        self.assertEqual(first["period"], "2025 год")

    def test_includes_preferred_ticker(self):
        tickers = {r["ticker"] for r in self.dividends}
        self.assertIn("SBERP", tickers)


if __name__ == "__main__":
    unittest.main()
