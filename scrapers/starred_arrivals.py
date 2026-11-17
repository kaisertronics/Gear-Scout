"""Starred-brand daily new-arrivals: ads first seen in the last 24 hours from the
makers the owner stars most.

Stored data only (the local database): no network calls, no scraping. The brands
come from the starred (favorited) ads; the ads come from one query on the last
day. Every result goes through scrapers/freshness.keep (never loosened) and the
caller's shared junk filter. The result is cached for a few minutes."""
from __future__ import annotations

import logging
import threading
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

_CACHE_SECS = 300
TOP_BRANDS = 6
_lock = threading.Lock()
_cache: dict = {"at": 0.0, "val": None}


def _brand(title) -> Optional[str]:
    try:
        from scrapers.enrich import canonical_brand
        return canonical_brand(title)
    except Exception:
        return None


def top_brands(titles, n: int = TOP_BRANDS) -> list:
    """The n makers that appear most among the starred titles, as [(brand, count)]."""
    c = Counter()
    for t in titles or []:
        b = _brand(t)
        if b:
            c[b] += 1
    return c.most_common(n)


def _load(hours: int):
    """One read of stars + one read of the last day's ads. Returns (star_titles, rows)."""
    from scrapers.store import _conn
    import sqlite3
    cut = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    c = _conn()
    try:
        c.row_factory = sqlite3.Row
        stars = [r[0] for r in c.execute("SELECT title FROM seen WHERE favorite = 1") if r[0]]
        rows = [dict(r) for r in c.execute(
            "SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND live_only = 0 AND hidden = 0 "
            "AND duplicate = 0 AND sold = 0 AND favorite = 0 AND first_seen >= ? "
            "ORDER BY first_seen DESC LIMIT 2000", (cut,))]
    finally:
        c.close()
    return stars, rows


def arrivals(junk_filter: Optional[Callable] = None, hours: int = 24, limit: int = 60) -> dict:
    """{"brands": [(brand, count)], "items": [ad dicts, newest first], "stars": n}.
    junk_filter(items) is the shared show-time filter (e.g. dashboard._sf(items, "feed")).
    Never raises; on any trouble it returns an empty result."""
    with _lock:
        v = _cache["val"]
        if v is not None and time.time() - _cache["at"] < _CACHE_SECS and v.get("limit") == limit:
            return v["data"]
    data = {"brands": [], "items": [], "stars": 0}
    try:
        stars, rows = _load(hours)
        data["stars"] = len(stars)
        brands = top_brands(stars)
        data["brands"] = brands
        names = {b for b, _ in brands}
        items = []
        if names:
            for r in rows:
                b = _brand(r.get("title"))
                if b in names:
                    r["starred_brand"] = b
                    items.append(r)
        if items:
            from scrapers import freshness
            items = freshness.keep(items)  # the normal freshness rule, unchanged
            if junk_filter:
                items = junk_filter(items)
        data["items"] = items[:limit]
    except Exception:
        logging.exception("Starred-brand arrivals failed")
    with _lock:
        _cache.update(at=time.time(), val={"limit": limit, "data": data})
    return data
