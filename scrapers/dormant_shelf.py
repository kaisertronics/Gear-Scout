"""Dormant-source bargain shelf (/starred-new panel).

Fresh, in-budget ads from three quieter sources (Alto Music B-Stock, Long & McQuade,
ShopGoodwill) that sit at least 25% under the model's used value. Stored data only: one
read-only database query, no site visits, nothing sent. Ads pass the shared freshness
rule (never loosened). Cached 5 minutes."""
import logging
import sqlite3
import time
from typing import Callable, Optional

from scrapers.cheapest_copy import _price, _site, age_text

log = logging.getLogger(__name__)
LIMIT = 8
MIN_PCT = 25
PRICE_MIN, PRICE_MAX = 500, 2000
SOURCES = ("alto music", "long & mcquade", "shopgoodwill")
CACHE_TTL = 300
_cache: dict = {"at": 0.0, "out": None}


def is_dormant_source(name) -> bool:
    n = (name or "").strip().lower()
    return any(n.startswith(s) for s in SOURCES)


def shelf(rows: list, key_fn: Callable, value_fn: Callable, limit: int = LIMIT,
          lo: float = PRICE_MIN, hi: float = PRICE_MAX, min_pct: float = MIN_PCT, now=None) -> list:
    """Pure function. rows: ads already passed through the freshness rule. Keeps ads from the
    three sources that are not hidden/sold/pending/duplicate, priced lo..hi, and at least
    min_pct under value_fn(key_fn(title)). Biggest % under first, then cheaper."""
    out = []
    for r in rows or []:
        if r.get("hidden") or r.get("sold") or r.get("pending") or r.get("duplicate"):
            continue
        if not is_dormant_source(r.get("source_name")):
            continue
        t, u = r.get("title"), r.get("url")
        p = _price(r.get("price"))
        if not t or not u or p is None or p <= 0 or p < lo or p > hi:
            continue
        k = key_fn(t)
        val = value_fn(k) if k else None
        if not val or val <= 0:
            continue
        pct = round((val - p) / val * 100)
        if pct < min_pct:
            continue
        out.append({"title": t, "price": p, "url": u, "source": _site(r.get("source_name")),
                    "pct_under": pct, "age": age_text(r, now)})
    out.sort(key=lambda x: (-x["pct_under"], x["price"]))
    return out[:limit]


def find(junk_filter: Optional[Callable] = None, limit: int = LIMIT) -> list:
    from scrapers import freshness, market_value as mv
    from scrapers.store import DB_PATH
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND live_only = 0 AND hidden = 0 "
            "AND duplicate = 0 AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0 "
            "AND (source_name LIKE 'Alto Music%' OR source_name LIKE 'Long & McQuade%' "
            "OR source_name LIKE 'ShopGoodwill%') "
            "ORDER BY first_seen DESC LIMIT 3000")]
    finally:
        conn.close()
    rows = freshness.keep(rows)  # the normal freshness rule, unchanged
    if junk_filter:
        rows = junk_filter(rows)
    rows = [r for r in rows if not mv.skip_listing(r.get("title") or "")]
    if not rows:
        return []
    idx = mv.index()

    def _val(k):
        v, n = idx.get(k, (None, 0))
        return v if v and n >= mv.MIN_N else None
    return shelf(rows, mv._key, _val, limit)


def lines(junk_filter: Optional[Callable] = None) -> list:
    """Cached for a few minutes. Never raises (returns [])."""
    if _cache["out"] is not None and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["out"]
    try:
        out = find(junk_filter)
    except Exception:
        log.exception("dormant shelf")
        return _cache["out"] or []
    _cache.update(at=time.time(), out=out)
    return out
