"""Skipped-brand list (slice 1): brands you've hidden 20+ times and never
starred. Read-only; nothing is hidden or changed automatically."""
from __future__ import annotations

import logging
import threading
import time

MIN_HIDDEN = 20
_CACHE_SECS = 300

_lock = threading.Lock()
_cache: dict = {"at": 0.0, "rows": []}


def starred_brand_counts() -> dict[str, int]:
    """{brand: how many starred ads of it}."""
    counts: dict[str, int] = {}
    from scrapers.enrich import canonical_brand
    from scrapers.store import _conn
    c = _conn()
    try:
        for (title,) in c.execute("SELECT title FROM seen WHERE favorite = 1"):
            b = canonical_brand(title)
            if b:
                counts[b] = counts.get(b, 0) + 1
    finally:
        c.close()
    return counts


def build_rows(hidden: dict, starred: dict, min_hidden: int = MIN_HIDDEN) -> list[dict]:
    rows = [{"brand": b, "hidden": n, "starred": 0}
            for b, n in hidden.items() if n >= min_hidden and not starred.get(b)]
    rows.sort(key=lambda r: (-r["hidden"], r["brand"]))
    return rows


def report() -> list[dict]:
    """[{brand, hidden, starred}] hidden most first, cached 5 minutes."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["rows"]
    try:
        from scrapers.hidden_brands import hidden_brand_counts
        rows = build_rows(hidden_brand_counts(), starred_brand_counts())
    except Exception:
        logging.exception("Couldn't build skipped-brand list")
        rows = _cache["rows"]
    with _lock:
        _cache.update(at=time.time(), rows=rows)
    return rows
