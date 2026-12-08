"""Tests for screening/filtering over the fundamentals snapshot."""

import unittest

from moex_fundamentals import screen

from . import common


class TestScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = common.load_fundamentals()

    def test_min_div_yield(self):
        result = screen.screen(self.records, min_div_yield=10)
        self.assertTrue(result)
        self.assertTrue(all(r["div_yield"] >= 10 for r in result))

    def test_max_pe(self):
        result = screen.screen(self.records, max_pe=5)
        self.assertTrue(result)
        self.assertTrue(all(r["pe"] is not None and r["pe"] <= 5 for r in result))

    def test_ev_ebitda_filter_excludes_banks(self):
        # Banks have no EV/EBITDA, so they must be filtered out entirely.
        result = screen.screen(self.records, min_ev_ebitda=0, max_ev_ebitda=10)
        tickers = {r["ticker"] for r in result}
        self.assertNotIn("SBER", tickers)
        self.assertIn("LKOH", tickers)
        self.assertTrue(all(r["ev_ebitda"] is not None for r in result))

    def test_sort_desc(self):
        result = screen.screen(self.records, sort_by="market_cap")
        caps = [r["market_cap"] for r in result]
        non_none = [c for c in caps if c is not None]
        # Non-None values are strictly descending; None values sort last.
        self.assertEqual(non_none, sorted(non_none, reverse=True))
        self.assertTrue(all(c is not None for c in caps[: len(non_none)]))

    def test_top(self):
        result = screen.screen(self.records, sort_by="div_yield", top=5)
        self.assertEqual(len(result), 5)

    def test_unknown_filter(self):
        with self.assertRaises(ValueError):
            screen.screen(self.records, min_bogus=1)

    def test_combined_filters(self):
        result = screen.screen(self.records, min_div_yield=8, max_pe=10, min_market_cap=100)
        self.assertTrue(result)
        for r in result:
            self.assertGreaterEqual(r["div_yield"], 8)
            self.assertLessEqual(r["pe"], 10)
            self.assertGreaterEqual(r["market_cap"], 100)


if __name__ == "__main__":
    unittest.main()
