"""Screening: filter and rank a list of fundamental records."""

from __future__ import annotations

# Filter key -> field on the record.
_FILTER_FIELD = {
    "min_pe": "pe", "max_pe": "pe",
    "min_pb": "pb", "max_pb": "pb",
    "min_ps": "ps", "max_ps": "ps",
    "min_ev_ebitda": "ev_ebitda", "max_ev_ebitda": "ev_ebitda",
    "min_roe": "roe", "max_roe": "roe",
    "min_roa": "roa", "max_roa": "roa",
    "min_div_yield": "div_yield", "max_div_yield": "div_yield",
    "min_market_cap": "market_cap", "max_market_cap": "market_cap",
    "min_ebitda_margin": "ebitda_margin", "max_ebitda_margin": "ebitda_margin",
    "max_debt_ebitda": "debt_ebitda",
}

SORTABLE_FIELDS = sorted(
    {
        "market_cap", "ev", "revenue", "net_income", "div_yield", "div_payout",
        "pe", "ps", "pb", "ev_ebitda", "ebitda_margin", "debt_ebitda", "roe",
        "roa", "net_interest_margin",
    }
)


def screen(
    records: list[dict],
    sort_by: str = "market_cap",
    desc: bool = True,
    top: int | None = None,
    **filters,
) -> list[dict]:
    """Return records passing all min/max filters, sorted by ``sort_by``.

    Filters are passed as keyword arguments such as ``min_pe=0``,
    ``max_pe=15``, ``min_div_yield=6``. Values are inclusive.
    """
    result: list[dict] = []
    for record in records:
        keep = True
        for key, value in filters.items():
            if value is None:
                continue
            field = _FILTER_FIELD.get(key)
            if field is None:
                raise ValueError(f"unknown filter: {key}")
            current = record.get(field)
            if current is None:
                keep = False
                break
            if key.startswith("min_") and current < value:
                keep = False
                break
            if key.startswith("max_") and current > value:
                keep = False
                break
        if keep:
            result.append(record)

    if sort_by not in SORTABLE_FIELDS and sort_by not in ("ticker", "name"):
        raise ValueError(f"unknown sort field: {sort_by}")

    # Records missing the sort field always go last, regardless of direction.
    present = [r for r in result if r.get(sort_by) is not None]
    missing = [r for r in result if r.get(sort_by) is None]
    present.sort(key=lambda r: r.get(sort_by), reverse=desc)
    result = present + missing
    return result[:top] if top else result
