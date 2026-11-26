"""Starred ones that sold: same model live now (/starred-new box).

For each starred ad that has sold, find live ads of the same model (other rows), run them
through the shared freshness rule (never loosened) and the page's junk filter, and show up
to 5 with the percent under the model's used value. Read-only database, show-time only,
sends nothing, writes no settings. Cached 5 minutes.
"""
import logging
import re
import sqlite3
import time
from typing import Callable, Optional

log = logging.getLogger(__name__)
LIMIT = 5
CACHE_TTL = 300
_cache: dict = {"at": 0.0, "out": None}


def _site(source) -> str:
    return re.split(r"\s+[—-]\s+", source or "", maxsplit=1)[0].strip() or "Other"


def pick(sold_keys: set, ads: list, value_fn: Callable, limit: int = LIMIT) -> list:
    """Pure function. ads: [{"key","title","url","price": float,"source"}] already fresh and
    still for sale. Keeps ads whose model key is in sold_keys; best (most under value) first."""
    out = []
    for a in ads or []:
        k, p = a.get("key"), a.get("price")
        if k not in sold_keys or not isinstance(p, (int, float)) or p <= 0:
            continue
        val = value_fn(k)
        pct = round((val - p) / val * 100) if val else None
        out.append({"title": a.get("title"), "url": a.get("url"), "price": p,
                    "source": a.get("source"), "value": val, "pct_under": pct})
    out.sort(key=lambda x: (x["pct_under"] is None, -(x["pct_under"] or 0), x["price"]))
    return out[:limit]


def find(junk_filter: Optional[Callable] = None, limit: int = LIMIT) -> list:
    from scrapers import freshness, market_value as mv
    from scrapers.enrich import parse_price
    from scrapers.store import DB_PATH
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        sold_titles = [r["title"] for r in conn.execute(
            "SELECT title FROM seen WHERE favorite = 1 AND sold = 1 AND title IS NOT NULL")]
        sold_keys = set()
        for t in sold_titles:
            k = mv._key(t) if t else None
            if k and not mv.skip_listing(t):
                sold_keys.add(k)
        if not sold_keys:
            return []
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND live_only = 0 AND hidden = 0 "
            "AND duplicate = 0 AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0 "
            "ORDER BY first_seen DESC LIMIT 3000")]
    finally:
        conn.close()
    rows = freshness.keep(rows)  # the normal freshness rule, unchanged
    if junk_filter:
        rows = junk_filter(rows)
    ads = []
    for r in rows:
        t = r.get("title") or ""
        k = mv._key(t) if t else None
        if k in sold_keys and not mv.skip_listing(t):
            ads.append({"key": k, "title": t, "url": r.get("url"), "price": parse_price(r.get("price")),
                        "source": _site(r.get("source_name"))})
    if not ads:
        return []
    idx = mv.index()

    def _val(k):
        v, n = idx.get(k, (None, 0))
        return v if v and n >= mv.MIN_N else None
    return pick(sold_keys, ads, _val, limit)


def lines(junk_filter: Optional[Callable] = None) -> list:
    """Cached for a few minutes. Never raises (returns [])."""
    if _cache["out"] is not None and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["out"]
    try:
        out = find(junk_filter)
    except Exception:
        log.exception("sold star live")
        return _cache["out"] or []
    _cache.update(at=time.time(), out=out)
    return out
