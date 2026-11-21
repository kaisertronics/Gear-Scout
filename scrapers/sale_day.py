"""Starred-brand sale-day pattern: for each starred maker, the weekday its ads most
often first appear and the weekday its prices most often drop.

Stored data only (the local database): no network calls. Arrival days come from
the first_seen dates of stored ads; price drops come from the price_history table
(consecutive stored prices where the newer one is lower). Both are read with one
query each, then counted in memory. The finished result is cached for about an
hour. A pattern is only shown when at least MIN_ADS ads (or drops) back it up."""
from __future__ import annotations

import logging
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Optional

_CACHE_SECS = 3600
MIN_ADS = 5
DAYS_BACK = 120
_DAYS = ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays"]
_lock = threading.Lock()
_cache: dict = {"at": 0.0, "key": None, "val": None}


def _weekday(stamp) -> Optional[int]:
    """0=Monday .. 6=Sunday for an ISO timestamp (shown in local time), else None."""
    try:
        d = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone().weekday()
    except Exception:
        return None


def pattern(stamps, verb: str, noun: str, min_ads: int = MIN_ADS) -> Optional[dict]:
    """Most common weekday among the timestamps. Returns
    {"day": "Tuesdays", "count": 5, "total": 12, "text": "Usually posted on Tuesdays (5 of 12 ads)"}
    or None when there are fewer than min_ads usable timestamps."""
    c = Counter()
    for s in stamps or []:
        w = _weekday(s)
        if w is not None:
            c[w] += 1
    total = sum(c.values())
    if total < min_ads:
        return None
    wd, n = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    if n * 7 <= total * 1.5:  # barely above an even spread: no real pattern
        return None
    day = _DAYS[wd]
    return {"day": day, "count": n, "total": total,
            "text": f"{verb} {day} ({n} of {total} {noun}{'' if total == 1 else 's'})"}


def build(ads, drops, brands, brand_of, min_ads: int = MIN_ADS) -> dict:
    """ads: [(title, first_seen)], drops: [(title, drop_timestamp)], brands: list of
    maker names, brand_of: title -> maker. Returns {brand: {"arrive": pattern|None,
    "drop": pattern|None}} (only makers with at least one pattern)."""
    want = set(brands)
    a: dict = {b: [] for b in want}
    d: dict = {b: [] for b in want}
    for t, s in ads or []:
        b = brand_of(t)
        if b in want:
            a[b].append(s)
    for t, s in drops or []:
        b = brand_of(t)
        if b in want:
            d[b].append(s)
    out = {}
    for b in brands:
        arrive = pattern(a[b], "Usually posted on", "ad", min_ads)
        drop = pattern(d[b], "Prices usually drop on", "drop", min_ads)
        if arrive or drop:
            out[b] = {"arrive": arrive, "drop": drop}
    return out


def _load():
    """Two reads: recent ads (title, first_seen) and price drops (title, when)."""
    from scrapers.store import _conn
    c = _conn()
    try:
        cut = datetime.fromtimestamp(time.time() - DAYS_BACK * 86400, timezone.utc).isoformat()
        ads = [(r[0], r[1]) for r in c.execute(
            "SELECT title, first_seen FROM seen WHERE title IS NOT NULL AND first_seen >= ? "
            "AND live_only = 0 AND duplicate = 0 LIMIT 40000", (cut,))]
        drops = []
        try:
            last = {}
            for gid, at, val, title in c.execute(
                    "SELECT h.global_id, h.at, h.value, s.title FROM price_history h "
                    "JOIN seen s ON s.global_id = h.global_id WHERE h.at >= ? "
                    "ORDER BY h.global_id, h.at, h.rowid LIMIT 80000", (cut,)):
                prev = last.get(gid)
                if prev is not None and val is not None and prev > val:
                    drops.append((title, at))
                if val is not None:
                    last[gid] = val
        except Exception:
            drops = []  # no price history available: show arrival days only
        return ads, drops
    finally:
        c.close()


def for_brands(brands) -> dict:
    """Cached (about an hour) sale-day patterns for the given makers. Never raises."""
    brands = list(brands or [])
    key = tuple(brands)
    with _lock:
        if _cache["val"] is not None and _cache["key"] == key and time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["val"]
    out: dict = {}
    try:
        if brands:
            from scrapers.enrich import canonical_brand
            ads, drops = _load()
            out = build(ads, drops, brands, canonical_brand)
    except Exception:
        logging.exception("Sale-day pattern failed")
        out = {}
    with _lock:
        _cache.update(at=time.time(), key=key, val=out)
    return out
