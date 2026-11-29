"""Show-time helper: "Same seller, N ads of this model" (a dealer posing as a private seller).

Looks only at listings already in the database. No site visits, no writes. When one
seller (case-insensitive) has 3 or more different ads of the same model
(scrapers.enrich.model_key) that are still for sale, not hidden, not duplicates and
seen in the last 30 days, each of those ads gets a small note. Any problem returns None.
"""
import threading
import time
from datetime import datetime, timedelta, timezone

from scrapers import bg_cache

MIN_ADS = 3
MAX_AGE_DAYS = 30
CACHE_SECONDS = 600
_cache = {"at": 0.0, "index": {}}
_lock = threading.Lock()


def _build() -> dict:
    """{(seller_lower, model_key): number of distinct ads} for groups of MIN_ADS or more."""
    from scrapers.enrich import model_key
    from scrapers.store import _conn
    since = (datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)).isoformat()
    with _conn() as conn:
        rows = conn.execute(
            "SELECT title, url, seller FROM seen WHERE seller IS NOT NULL AND TRIM(seller) != ''"
            " AND COALESCE(sold, 0) = 0 AND COALESCE(hidden, 0) = 0 AND COALESCE(duplicate, 0) = 0"
            " AND COALESCE(last_seen, first_seen, '') >= ?", (since,)).fetchall()
    return _group(rows, model_key)


def _group(rows, model_key) -> dict:
    """Pure grouping step: rows of (title, url, seller) -> counts of distinct ads per seller+model."""
    groups = {}
    for title, url, seller in rows:
        seller = (seller or "").strip().lower()
        key = model_key(title)
        if seller and key:
            groups.setdefault((seller, key), set()).add(url or title)
    return {k: len(v) for k, v in groups.items() if len(v) >= MIN_ADS}


def _refresh() -> None:
    now = time.time()
    idx = _build()
    with _lock:
        _cache.update(at=now, index=idx)


def repeat_note(listing) -> dict | None:
    """{'n': 3, 'text': 'Same seller, 3 ads of this model'} or None."""
    try:
        if not hasattr(listing, "get"):
            return None
        seller = (listing.get("seller") or "").strip().lower()
        if not seller:
            return None
        from scrapers.enrich import model_key
        key = model_key(listing.get("title"))
        if not key:
            return None
        bg_cache.refresh_if_stale(_cache, CACHE_SECONDS, _refresh)
        with _lock:
            n = _cache["index"].get((seller, key))
        if not n or n < MIN_ADS:
            return None
        return {"n": n, "text": f"Same seller, {n} ads of this model"}
    except Exception:
        return None
