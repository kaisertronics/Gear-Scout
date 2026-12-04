"""Show-time helper: "Dealers ask ~$X" for a model, from shop ads already in the database.

Looks only at listings already collected from shops (the same shop sources the
restock watcher uses). No site visits, no writes. When 2 or more different shop
ads of the same model (scrapers.enrich.model_key) are still for sale, the middle
(median) asking price is the "ceiling" a private seller shouldn't beat by much
the wrong way. Any problem returns None.
"""
import sqlite3
import statistics
import threading
import time
from datetime import datetime, timedelta, timezone

MIN_ADS = 2
MAX_AGE_DAYS = 3        # a shop ad counts if its shop still listed it this recently
CACHE_SECONDS = 600
_cache = {"at": 0.0, "names": None, "index": {}}
_lock = threading.Lock()


def summarize(prices) -> dict | None:
    """{'n': count, 'low', 'mid', 'high'} from asking prices, or None with fewer than 2 usable."""
    vals = sorted(p for p in prices if isinstance(p, (int, float)) and p > 0)
    if len(vals) < MIN_ADS:
        return None
    return {"n": len(vals), "low": vals[0], "mid": statistics.median(vals), "high": vals[-1]}


def _build(names) -> dict:
    from scrapers.enrich import model_key, parse_price
    from scrapers.store import _conn
    since = (datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)).isoformat()
    marks = ",".join("?" * len(names))
    groups = {}
    with _conn() as conn:
        rows = conn.execute(
            f"SELECT title, price, url FROM seen WHERE source_name IN ({marks}) AND price IS NOT NULL"
            " AND COALESCE(sold, 0) = 0 AND COALESCE(hidden, 0) = 0 AND COALESCE(duplicate, 0) = 0"
            " AND COALESCE(last_seen, first_seen, '') >= ?", (*names, since)).fetchall()
    for title, price, url in rows:
        key = model_key(title)
        val = parse_price(price)
        if key and val and val > 0:
            groups.setdefault(key, {})[url or title] = val
    out = {}
    for key, ads in groups.items():
        s = summarize(list(ads.values()))
        if s:
            out[key] = s
    return out


def dealer_ask(listing, names) -> dict | None:
    """{'text': 'Dealers ask ~$1,200', 'n': 3, 'low':..., 'high':...} for a non-shop ad, or None."""
    try:
        if not hasattr(listing, "get") or not names:
            return None
        if listing.get("source_name") in names:
            return None
        from scrapers.enrich import model_key
        key = model_key(listing.get("title"))
        if not key:
            return None
        now = time.time()
        fs = frozenset(names)
        with _lock:
            stale = now - _cache["at"] > CACHE_SECONDS or _cache["names"] != fs
        if stale:
            # Never blocks a page: built in the background (no note meanwhile on a cold start).
            from scrapers import bg_cache

            def _refresh():
                idx = _build(sorted(fs))
                with _lock:
                    _cache.update(at=time.time(), names=fs, index=idx)
                return idx
            bg_cache.get("dealer-ceiling:" + "|".join(sorted(fs)), _refresh, CACHE_SECONDS, None)
        with _lock:
            s = _cache["index"].get(key)
        if not s:
            return None
        return dict(s, text=f"Dealers ask ~${s['mid']:,.0f}")
    except Exception:
        return None
