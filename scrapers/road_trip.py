"""Weekend pickup road-trip planner (/starred-new panel).

Groups fresh, in-budget local ads (Facebook, Craigslist, OfferUp...) for models the owner has
starred by town, so one drive can collect two or three pieces. Only groups of 2+ ads show.
Stored data only: one read-only database query, no site visits, nothing sent. Ads pass the
shared freshness rule (never loosened) and the page's junk filter. Cached 5 minutes."""
import logging
import re
import sqlite3
import time
from typing import Callable, Optional

from scrapers.cheapest_copy import _price, _site, age_text

log = logging.getLogger(__name__)
LIMIT = 4            # most trips to show
PER_TRIP = 4         # most ads listed under one trip
PRICE_MIN, PRICE_MAX = 500, 2000
CACHE_TTL = 300
_cache: dict = {"at": 0.0, "out": None}
_LOCAL = re.compile(r"^(?:FB |Facebook|Craigslist|OfferUp|Kijiji|seattle group)", re.I)


def area_key(location) -> str:
    """Town (and state when given) from the stored place, lower-case, e.g. 'Listed In Oceanside, CA'
    -> 'oceanside, ca'. '' when there is nothing usable."""
    s = str(location or "").split(" @")[0].strip()
    s = re.sub(r"^(?:listed\s+in|in)\s+", "", s, flags=re.I)
    s = re.sub(r"[^a-z0-9, ]+", " ", s.lower())
    s = re.sub(r"\s+", " ", s).strip(" ,")
    return re.sub(r"\s*,\s*", ", ", s)


def _area_label(location) -> str:
    s = re.sub(r"^(?:listed\s+in|in)\s+", "", str(location or "").split(" @")[0].strip(), flags=re.I)
    return s.title() if s.islower() or s.isupper() else s


def trips(star_rows: list, live_rows: list, key_fn: Callable, limit: int = LIMIT, per_trip: int = PER_TRIP,
          lo: float = PRICE_MIN, hi: float = PRICE_MAX, now=None) -> list:
    """Pure function. star_rows: starred ads (only 'title' used). live_rows: ads already passed
    through the freshness rule. Keeps local-pickup ads for a starred model, priced lo..hi, not
    hidden/sold/pending/duplicate, that have a place; groups them by town. Returns
    [{'area', 'count', 'total', 'ads': [{'model','title','price','url','source','age'}]}] for
    towns with 2+ different ads, biggest trips (most ads, then lowest total) first."""
    keys = {}
    for s in star_rows or []:
        t = s.get("title")
        k = key_fn(t) if t else None
        if k and k not in keys:
            keys[k] = t
    groups, seen_urls = {}, set()
    for r in live_rows or []:
        if r.get("hidden") or r.get("sold") or r.get("pending") or r.get("duplicate"):
            continue
        if not _LOCAL.match(r.get("source_name") or ""):
            continue  # shops, eBay and Reverb ship; a pickup trip is for local sellers
        t, u = r.get("title"), r.get("url")
        p = _price(r.get("price"))
        if not t or not u or u in seen_urls or p is None or p < lo or p > hi:
            continue
        k = key_fn(t)
        a = area_key(r.get("location"))
        if k not in keys or not a:
            continue
        seen_urls.add(u)
        g = groups.setdefault(a, {"area": _area_label(r.get("location")), "ads": []})
        g["ads"].append({"model": keys[k], "title": t, "price": p, "url": u,
                         "source": _site(r.get("source_name")), "age": age_text(r, now)})
    out = []
    for g in groups.values():
        if len(g["ads"]) < 2:
            continue
        g["ads"].sort(key=lambda x: x["price"])
        g["count"] = len(g["ads"])
        g["total"] = sum(x["price"] for x in g["ads"])
        g["ads"] = g["ads"][:per_trip]
        out.append(g)
    out.sort(key=lambda g: (-g["count"], g["total"]))
    return out[:limit]


def find(junk_filter: Optional[Callable] = None, limit: int = LIMIT) -> list:
    from scrapers import freshness, market_value as mv
    from scrapers.store import DB_PATH
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        stars = [dict(r) for r in conn.execute(
            "SELECT title FROM seen WHERE favorite = 1 AND title IS NOT NULL")]
        stars = [s for s in stars if not mv.skip_listing(s["title"])]
        if not stars:
            return []
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND live_only = 0 AND hidden = 0 "
            "AND duplicate = 0 AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0 "
            "AND location IS NOT NULL AND location != '' "
            "ORDER BY first_seen DESC LIMIT 3000")]
    finally:
        conn.close()
    rows = freshness.keep(rows)  # the normal freshness rule, unchanged
    if junk_filter:
        rows = junk_filter(rows)
    rows = [r for r in rows if not mv.skip_listing(r.get("title") or "")]
    if not rows:
        return []
    return trips(stars, rows, mv._key, limit)


def lines(junk_filter: Optional[Callable] = None) -> list:
    """Cached for a few minutes. Never raises (returns [])."""
    if _cache["out"] is not None and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["out"]
    try:
        out = find(junk_filter)
    except Exception:
        log.exception("road trip")
        return _cache["out"] or []
    _cache.update(at=time.time(), out=out)
    return out
