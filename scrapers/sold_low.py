"""'Sold as low as $X (Reverb)' line for cards of starred models.

Looks at the confirmed sales Gear Scout has saved (the confirmed_sales table, filled when a
Reverb ad really sold) and keeps the lowest price per model, but only for models you have
starred. Built once and reused for a few minutes (never per card). Read-only database,
show-time only, sends nothing, writes nothing.
"""
import logging
import sqlite3
import threading
import time
from typing import Optional

log = logging.getLogger(__name__)
CACHE_TTL = 600
SITE = "Reverb"  # record_sale only ever stores Reverb listings that really sold
_cache: dict = {"at": 0.0, "map": None}
_lock = threading.Lock()


def build_map(starred_titles: list, sales: list) -> dict:
    """Pure function. sales: [(title, price)]. Returns {model key: {"price", "n"}} for starred
    model keys only, the lowest sold price and how many sales it came from."""
    from scrapers import market_value as mv
    stars = set()
    for t in starred_titles or []:
        k = mv._key(t) if t else None
        if k and not mv.skip_listing(t):
            stars.add(k)
    out: dict = {}
    for t, p in sales or []:
        if not t or not isinstance(p, (int, float)) or p <= 0 or mv.skip_listing(t):
            continue
        k = mv._key(t)
        if k not in stars:
            continue
        cur = out.get(k)
        if cur is None:
            out[k] = {"price": float(p), "n": 1}
        else:
            cur["n"] += 1
            cur["price"] = min(cur["price"], float(p))
    return out


def _load() -> dict:
    from scrapers.store import DB_PATH
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=30)
    try:
        stars = [r[0] for r in conn.execute("SELECT title FROM seen WHERE favorite = 1 AND title IS NOT NULL")]
        try:
            sales = [(r[0], r[1]) for r in conn.execute("SELECT title, price FROM confirmed_sales")]
        except sqlite3.Error:  # table not created yet: no confirmed sales
            sales = []
    finally:
        conn.close()
    return build_map(stars, sales)


def sold_map() -> dict:
    """Cached for a few minutes. Never raises (returns {})."""
    if _cache["map"] is not None and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["map"]
    # Never blocks a page: the first use after a restart builds in the background (no line
    # on the cards meanwhile); a stale map is used while a background thread refreshes it.
    from scrapers import bg_cache
    return bg_cache.get("sold-low-map", sold_map_blocking, CACHE_TTL, {})


def sold_map_blocking() -> dict:
    """The full build, waiting for it. For background threads / warmers."""
    with _lock:
        if _cache["map"] is not None and time.time() - _cache["at"] < CACHE_TTL:
            return _cache["map"]
        try:
            m = _load()
        except Exception:
            log.exception("sold low")
            return _cache["map"] or {}
        _cache.update(at=time.time(), map=m)
        return m


MIN_GAP = 15  # sold-based discount must be this many points smaller than the comp one


def vs_sold(title: Optional[str], price, comp_pct, sold: Optional[tuple] = None) -> Optional[dict]:
    """{"sold", "pct", "text"} when recent confirmed sales of this model (median, 3+ sales,
    from market_value's already-built cache) make the ad's discount at least MIN_GAP points
    smaller than the listing-comp discount comp_pct. Else None. No queries, no network.
    sold: optional (median, n) override for tests."""
    try:
        if not title or not isinstance(price, (int, float)) or price <= 0 or not isinstance(comp_pct, (int, float)):
            return None
        from scrapers import market_value as mv
        if sold is None:
            k = mv._key(title)
            if not k or mv.skip_listing(title):
                return None
            mv.index()
            sold = (mv._cache.get("sold") or {}).get(k)
        if not sold or sold[1] < mv.MIN_N or not sold[0] or sold[0] <= 0:
            return None
        pct = round((1 - price / sold[0]) * 100)
        if comp_pct - pct < MIN_GAP:
            return None
        ref = f"${sold[0]:,.0f}"
        text = f"vs sold ~{ref}: " + (f"only {pct}% under" if pct > 0 else "no discount")
        return {"sold": sold[0], "n": sold[1], "pct": pct, "text": text}
    except Exception:
        return None


def for_title(title: Optional[str], m: Optional[dict] = None) -> Optional[dict]:
    """{"price", "n", "site", "text"} when a starred model matching this title has a confirmed
    sale, else None."""
    if not title:
        return None
    try:
        from scrapers import market_value as mv
        if mv.skip_listing(title):
            return None
        k = mv._key(title)
        hit = (m if m is not None else sold_map()).get(k) if k else None
    except Exception:
        return None
    if not hit:
        return None
    price = hit["price"]
    return {"price": price, "n": hit["n"], "site": SITE,
            "text": f"Sold as low as ${price:,.0f} ({SITE})"}
