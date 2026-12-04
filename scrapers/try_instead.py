"""Offers page "Try this instead" (item 482).

For an offer the seller declined or never answered, list up to 2 other ads of the same model
that are fresh, still for sale and within the owner's usual budget, cheapest first. Other
sellers only (never the same link or same seller). Stored data only: one read-only database
query, no site visits, nothing sent or saved. Ads must pass the shared freshness rule
(scrapers/freshness.py, never loosened); if none are fresh the offer shows nothing."""
import logging
import re
import sqlite3
from datetime import datetime, timezone
from typing import Callable, Optional

log = logging.getLogger(__name__)
REPLIES = ("declined", "no_reply")
MAX_PRICE = 2000   # top of the owner's usual budget
PER_OFFER = 2
MAX_OFFERS = 30    # most recent offers looked at


def _site(source) -> str:
    return re.split(r"\s+[—-]\s+", source or "", maxsplit=1)[0].strip() or "Other"


def _price(v) -> Optional[float]:
    if isinstance(v, (int, float)):
        return float(v)
    from scrapers.enrich import parse_price
    try:
        return parse_price(v)
    except Exception:
        return None


def _age(row: dict, now: Optional[datetime] = None) -> str:
    from scrapers.cheapest_copy import age_text
    return age_text(row, now)


def pick(offers: list, rows: list, key_fn: Callable, max_price: float = MAX_PRICE,
         per_offer: int = PER_OFFER, now: Optional[datetime] = None) -> dict:
    """Pure function. offers: logged offers (id, url, title, seller, reply). rows: ads that are
    ALREADY fresh (freshness.keep) and for sale. Returns {offer_id: [up to per_offer ads]}
    for declined / no-reply offers only, cheapest first; offers with no match are omitted."""
    by_key: dict = {}
    for r in rows or []:
        if r.get("hidden") or r.get("sold") or r.get("pending") or r.get("duplicate"):
            continue
        t, u = r.get("title"), r.get("url")
        p = _price(r.get("price"))
        if not t or not u or p is None or p <= 0 or p > max_price:
            continue
        k = key_fn(t)
        if k:
            by_key.setdefault(k, []).append((p, r))
    out: dict = {}
    for o in offers or []:
        if o.get("reply") not in REPLIES or not o.get("id") or not o.get("title"):
            continue
        k = key_fn(o["title"])
        if not k or k not in by_key:
            continue
        seller = (o.get("seller") or "").strip().lower()
        seen_sellers = {seller} if seller else set()
        picks = []
        for p, r in sorted(by_key[k], key=lambda x: x[0]):
            if r.get("url") == o.get("url"):
                continue
            s = (r.get("seller") or "").strip().lower()
            if s and s in seen_sellers:
                continue
            if s:
                seen_sellers.add(s)
            picks.append({"title": r.get("title"), "url": r.get("url"), "price": p,
                          "source": _site(r.get("source_name")), "age": _age(r, now)})
            if len(picks) >= per_offer:
                break
        if picks:
            out[o["id"]] = picks
    return out


def find(offers: Optional[list] = None) -> dict:
    from scrapers import freshness, market_value as mv, offer_log
    from scrapers.store import DB_PATH
    items = offer_log.load() if offers is None else offers
    items = [o for o in items if o.get("reply") in REPLIES][-MAX_OFFERS:]
    if not items:
        return {}
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM seen WHERE url IS NOT NULL AND url != '' AND live_only = 0 AND hidden = 0 "
            "AND duplicate = 0 AND COALESCE(sold, 0) = 0 AND COALESCE(pending, 0) = 0 "
            "ORDER BY first_seen DESC LIMIT 3000")]
    finally:
        conn.close()
    rows = freshness.keep(rows)  # the normal freshness rule, unchanged
    rows = [r for r in rows if not mv.skip_listing(r.get("title") or "")]
    if not rows:
        return {}
    return pick(items, rows, mv._key)


def cached() -> dict:
    """Page-safe: last answer at once ({} until the first background run finishes)."""
    from scrapers import bg_cache
    try:
        return bg_cache.get("offers-try-instead", find, 300, {}) or {}
    except Exception:
        log.exception("try instead")
        return {}
