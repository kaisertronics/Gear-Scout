"""Chip helper: is this ad from a brand the owner has starred 3+ times?

Show-time only. Reads starred titles from the local database (cached 5 minutes).
Sends nothing and makes no network calls. Never raises.
"""
import threading
import time

MIN_STARS = 3
_TTL = 300
_lock = threading.Lock()
_cache = {"at": 0.0, "counts": {}}


def _load_counts() -> dict:
    from scrapers.store import _conn
    from scrapers.starred_arrivals import top_brands
    c = _conn()
    try:
        titles = [r[0] for r in c.execute("SELECT title FROM seen WHERE favorite = 1") if r[0]]
    finally:
        c.close()
    return {b: n for b, n in top_brands(titles, n=100000)}


def starred_brand_counts() -> dict:
    """{brand: number of starred ads}, cached for 300 seconds. {} on any error."""
    try:
        with _lock:
            now = time.time()
            if now - _cache["at"] < _TTL:
                return _cache["counts"]
        counts = _load_counts()
        with _lock:
            _cache["at"] = time.time()
            _cache["counts"] = counts
        return counts
    except Exception:
        return {}


def is_streak_brand(title, counts=None) -> bool:
    """True when the title's brand has MIN_STARS or more starred ads."""
    try:
        if not title:
            return False
        if counts is None:
            counts = starred_brand_counts()
        from scrapers.enrich import canonical_brand
        b = canonical_brand(title)
        return bool(b) and int(counts.get(b, 0)) >= MIN_STARS
    except Exception:
        return False
