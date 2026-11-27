"""Cheapest-live-copy board (/starred-new panel).

For each model the owner has starred (sold ones count too: the model is still wanted),
show the cheapest copy for sale right now and how far under the model's used value it is.
Stored data only: one read-only database query, no site visits. Live copies pass the
shared freshness rule (never loosened) and the page's junk filter. Cached 5 minutes."""
import logging
import re
import sqlite3
import time
from datetime import datetime, timezone
from typing import Callable, Optional

log = logging.getLogger(__name__)
LIMIT = 8
CACHE_TTL = 300
_cache: dict = {"at": 0.0, "out": None}


def _site(source) -> str:
    return re.split(r"\s+[—-]\s+", source or "", maxsplit=1)[0].strip() or "Other"


def _when(v) -> Optional[datetime]:
    if not v:
        return None
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def age_text(row: dict, now: Optional[datetime] = None) -> str:
    """'today', '1 day ago', '3 days ago' from posted_at (else first_seen); '' if unknown."""
    d = _when(row.get("posted_at")) or _when(row.get("first_seen"))
    if not d:
        return ""
    days = max(0, ((now or datetime.now(timezone.utc)) - d).days)
    return "today" if days == 0 else ("1 day ago" if days == 1 else f"{days} days ago")


def _price(v) -> Optional[float]:
    if isinstance(v, (int, float)):
        return float(v)
    from scrapers.enrich import parse_price
    try:
        return parse_price(v)
    except Exception:
        return None


def board(star_rows: list, live_rows: list, key_fn: Callable, value_fn: Optional[Callable] = None,
          limit: int = LIMIT, now: Optional[datetime] = None) -> list:
    """Pure function. star_rows: starred ads (any state, only 'title' used). live_rows: ads
    already fresh and for sale (title, url, price, source_name, posted_at/first_seen; skip
    flags hidden/sold/pending/duplicate are re-checked). key_fn(title) -> model key or None;
    value_fn(key) -> used value or None. One row per starred model: its cheapest copy.
    Biggest % under value first, then cheaper."""
    keys = {}
    for s in star_rows or []:
        t = s.get("title")
        k = key_fn(t) if t else None
        if k and k not in keys:
            keys[k] = t
    best = {}
    for r in live_rows or []:
        if r.get("hidden") or r.get("sold") or r.get("pending") or r.get("duplicate"):
            continue
        t, u = r.get("title"), r.get("url")
        p = _price(r.get("price"))
        if not t or not u or p is None or p <= 0:
            continue
        k = key_fn(t)
        if k not in keys:
            continue
        if k not in best or p < best[k][0]:
            best[k] = (p, r)
    out = []
    for k, (p, r) in best.items():
        val = value_fn(k) if value_fn else None
        pct = round((val - p) / val * 100) if val else None
        out.append({"model": keys[k], "title": r.get("title"), "price": p, "url": r.get("url"),
                    "source": _site(r.get("source_name")), "pct_under": pct, "age": age_text(r, now)})
    out.sort(key=lambda x: (x["pct_under"] is None, -(x["pct_under"] or 0), x["price"]))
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
    return board(stars, rows, mv._key, _val, limit)


def lines(junk_filter: Optional[Callable] = None) -> list:
    """Cached for a few minutes. Never raises (returns [])."""
    if _cache["out"] is not None and time.time() - _cache["at"] < CACHE_TTL:
        return _cache["out"]
    try:
        out = find(junk_filter)
    except Exception:
        log.exception("cheapest copy")
        return _cache["out"] or []
    _cache.update(at=time.time(), out=out)
    return out
