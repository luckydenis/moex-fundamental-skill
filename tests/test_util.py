"""Unit tests for parsing helpers."""

import unittest

from moex_fundamentals.util import parse_date_ru, parse_number, strip_tags


class TestParseNumber(unittest.TestCase):
    def test_int(self):
        self.assertEqual(parse_number(42), 42.0)

    def test_space_thousands(self):
        self.assertEqual(parse_number("4 012"), 4012.0)
        self.assertEqual(parse_number("1 313.4"), 1313.4)

    def test_percent(self):
        self.assertEqual(parse_number("11.7%"), 11.7)
        self.assertEqual(parse_number("13,6%"), 13.6)

    def test_comma_decimal(self):
        self.assertEqual(parse_number("37,64"), 37.64)
        self.assertEqual(parse_number("277,43"), 277.43)

    def test_negative(self):
        self.assertEqual(parse_number("-0.3"), -0.3)
        self.assertEqual(parse_number("(1.2)"), -1.2)

    def test_currency_marker(self):
        self.assertEqual(parse_number("37,64₽"), 37.64)

    def test_empty(self):
        for value in ("", "-", "—", "n/a", "N/A", "нет", None):
            self.assertIsNone(parse_number(value))

    def test_both_separators(self):
        self.assertEqual(parse_number("1,234.56"), 1234.56)
        self.assertEqual(parse_number("1.234,56"), 1234.56)


class TestStripTags(unittest.TestCase):
    def test_strip_and_unescape(self):
        self.assertEqual(strip_tags("<a href='/x'>Лукойл</a>"), "Лукойл")
        self.assertEqual(strip_tags("<strong>13,6%</strong>"), "13,6%")

    def test_br_to_space(self):
        self.assertEqual(strip_tags("Див.<br/>доходность"), "Див. доходность")


class TestParseDateRu(unittest.TestCase):
    def test_dmy(self):
        self.assertEqual(parse_date_ru("20.07.2026").isoformat(), "2026-07-20")

    def test_iso(self):
        self.assertEqual(parse_date_ru("2026-07-20").isoformat(), "2026-07-20")

    def test_empty(self):
        self.assertIsNone(parse_date_ru(""))
        self.assertIsNone(parse_date_ru(None))


if __name__ == "__main__":
    unittest.main()
