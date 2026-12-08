"""moex-fundamentals — fundamental analysis of Moscow Exchange (MOEX) equities.

Data sources (no API keys required):
  * MOEX ISS API — securities, quotes, daily candles (historical prices).
  * Smart-lab.ru — fundamental multipliers (P/E, P/B, EV/EBITDA, ROE, margins)
    and dividend history.

The package uses only the Python standard library.
"""

__version__ = "0.1.0"

__all__ = [
    "iss",
    "smartlab",
    "metrics",
    "screen",
    "report",
    "cli",
]
