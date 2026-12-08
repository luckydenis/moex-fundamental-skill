"""Snapshot real data into ``tests/fixtures`` for offline, reproducible tests.

Run from the repository root:

    python3 tools/build_fixtures.py

It fetches every URL the skill uses over the network and caches each response
keyed by the same ``cache_key`` that ``http.get`` uses in offline mode, so the
test suite and ``--offline-dir`` runs read exactly these snapshots.
"""

from __future__ import annotations

import json
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

import moex_fundamentals.http as http  # noqa: E402
from moex_fundamentals import iss, smartlab  # noqa: E402

CACHE_DIR = os.path.join(REPO_ROOT, "tests", "fixtures")

captured: dict[str, str] = {}


def capture_get(url, timeout=http.DEFAULT_TIMEOUT, offline_dir=None):
    # Force the network and persist into the cache directory.
    data = http.fetch_to(url, CACHE_DIR, timeout=timeout)
    captured[url] = http.cache_key(url)
    return data


def main() -> None:
    http.get = capture_get  # type: ignore[assignment]

    smartlab.fetch_fundamentals()
    smartlab.fetch_dividends("SBER")
    smartlab.fetch_dividends("LKOH")

    iss.security("SBER")
    iss.security("LKOH")
    iss.quote("SBER")
    iss.quote("LKOH")
    # A fixed, fully historical two-year window: immutable and under the
    # 500-candle ISS page size, so tests stay reproducible forever.
    iss.candles("SBER", "2022-01-01", "2023-12-31")
    iss.candles("LKOH", "2022-01-01", "2023-12-31")
    iss.share_list()

    manifest_path = os.path.join(CACHE_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(captured, fh, ensure_ascii=False, indent=2)

    print(f"Wrote {len(captured)} fixtures to {CACHE_DIR}")


if __name__ == "__main__":
    main()
