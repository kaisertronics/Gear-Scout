"""Show-time helper: "Seller has N more ads, ask for a bundle price".

When one seller (same site family, non-empty name) has 2 or more OTHER fresh,
still-for-sale ads of DIFFERENT models, the card gets a small hint to ask for a
bundle price. Same-model groups are scrapers/repeat_lister.py's job, so they are
not counted here. Shops (20+ live ads from one seller) and cheap accessories are
skipped. Reads the stored listings only: no site visits, no writes, sends nothing,
hides nothing. Any problem returns None.
"""
import re
import threading
import time
from datetime import datetime, timedelta, timezone

from scrapers import bg_cache

MIN_OTHER = 2
SHOP_ADS = 20
CACHE_SECONDS = 600
ACCESSORY_MAX_PRICE = 150
_cache = {"at": 0.0, "index": {}}
_lock = threading.Lock()

_ACCESSORY = re.compile(
    r"\b(cables?|cords?|patch\s*bay|patchbay|snakes?|adapters?|adaptors?|connectors?|xlr|"
    r"knobs?|caps?|fuses?|power\s*supply|mic\s*clips?|clips?|screws?|rails?|blank\s*panel|"
    r"bag|gig\s*bag|manual|cover|strap|stand|shock\s*mount|case)\b", re.I)


def _is_accessory(title, price) -> bool:
    try:
        from scrapers.enrich import parse_price
        p = parse_price(price)
    except Exception:
        p = None
    if p is not None and p >= ACCESSORY_MAX_PRICE:
        return False
    return bool(_ACCESSORY.search(title or ""))


def _group(rows, now=None) -> dict:
    """Pure step. rows: dicts from the seen table. Returns
    {(family, seller_lower): {model_key: set(urls)}} for sellers that are not shops,
    counting only fresh, still-for-sale, non-accessory ads with a known model."""
    from scrapers import freshness
    from scrapers.enrich import model_key, source_family
    now = now or datetime.now(timezone.utc)
    live, models = {}, {}
    for r in rows:
        seller = (r.get("seller") or "").strip().lower()
        if not seller:
            continue
        if freshness.why_stale(r, now=now, relist_first={}, telex=False):
            continue
        who = (source_family(r.get("url")), seller)
        ident = r.get("url") or r.get("title")
        live.setdefault(who, set()).add(ident)
        key = model_key(r.get("title"))
        if key and not _is_accessory(r.get("title"), r.get("price")):
            models.setdefault(who, {}).setdefault(key, set()).add(ident)
    return {w: m for w, m in models.items() if len(live.get(w, ())) < SHOP_ADS}


def _build() -> dict:
    from scrapers.store import _conn
    since = (datetime.now(timezone.utc) - timedelta(days=14)).isoformat()
    with _conn() as conn:
        conn.row_factory = None
        cur = conn.execute(
            "SELECT title, url, price, seller, source_name, sold, pending, hidden, duplicate, last_seen,"
            " confirmed_live_at, first_seen, posted_at, description FROM seen"
            " WHERE seller IS NOT NULL AND TRIM(seller) != '' AND COALESCE(sold, 0) = 0"
            " AND COALESCE(hidden, 0) = 0 AND COALESCE(duplicate, 0) = 0"
            " AND COALESCE(last_seen, first_seen, '') >= ?", (since,))
        names = [d[0] for d in cur.description]
        rows = [dict(zip(names, t)) for t in cur.fetchall()]
    return _group(rows)


def _refresh() -> None:
    now = time.time()
    idx = _build()
    with _lock:
        _cache.update(at=now, index=idx)


def bundle_note(listing) -> dict | None:
    """{'n': 3, 'text': 'Seller has 3 more ads, ask for a bundle price'} or None."""
    try:
        if not hasattr(listing, "get"):
            return None
        seller = (listing.get("seller") or "").strip().lower()
        if not seller:
            return None
        from scrapers.enrich import model_key, source_family
        key = model_key(listing.get("title"))
        if not key or _is_accessory(listing.get("title"), listing.get("price")):
            return None
        bg_cache.refresh_if_stale(_cache, CACHE_SECONDS, _refresh)
        with _lock:
            models = _cache["index"].get((source_family(listing.get("url")), seller))
        if not models:
            return None
        n = sum(len(urls) for k, urls in models.items() if k != key)
        if n < MIN_OTHER:
            return None
        return {"n": n, "text": f"Seller has {n} more ads, ask for a bundle price"}
    except Exception:
        return None
