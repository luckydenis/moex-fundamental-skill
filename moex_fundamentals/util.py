"""Shared parsing helpers: HTML text extraction and number parsing."""

from __future__ import annotations

import re
from html import unescape

_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"[\u00a0\u202f\s]+")


def strip_tags(text: str) -> str:
    """Remove HTML tags and unescape entities, collapsing whitespace."""
    text = _TAG_RE.sub(" ", text or "")
    text = unescape(text)
    return _SPACE_RE.sub(" ", text).strip()


def parse_number(value) -> float | None:
    """Parse a human-formatted number into a float, or ``None``.

    Handles Russian and international conventions:
      * "4 012"        -> 4012.0      (space thousands separator)
      * "1 313.4"      -> 1313.4
      * "11.7%"        -> 11.7
      * "37,64"        -> 37.64       (comma decimal separator)
      * "13,6%"        -> 13.6
      * "-0.3"         -> -0.3
      * "(1.2)"        -> -1.2
      * "", "-", "—"   -> None
    """
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip()
    if not text:
        return None

    text = text.replace("\u00a0", " ").replace("\u202f", " ")
    text = text.replace("₽", "").replace("%", "").strip()
    text = _SPACE_RE.sub("", text)  # drop thousand-separator spaces

    if text in ("", "-", "—", "--", "n/a", "N/A", "нет"):
        return None

    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]

    has_comma = "," in text
    has_dot = "." in text
    if has_comma and has_dot:
        # The last separator is the decimal mark; the other is thousands.
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif has_comma:
        text = text.replace(",", ".")

    try:
        result = float(text)
    except ValueError:
        return None
    return -result if negative else result


def parse_date_ru(value: str):
    """Parse a Russian ``dd.mm.yyyy`` date string into ``datetime.date``."""
    from datetime import date

    text = (value or "").strip()
    if not text:
        return None
    for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return date.fromisoformat(text if fmt == "%Y-%m-%d" else _iso_from_dmy(text))
        except ValueError:
            continue
    return None


def _iso_from_dmy(text: str) -> str:
    parts = text.split(".")
    if len(parts) != 3:
        raise ValueError(text)
    day, month, year = parts
    return f"{year}-{month}-{day}"
