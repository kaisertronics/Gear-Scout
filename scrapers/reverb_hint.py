"""Reverb lowest price for a model, shown on Facebook/Craigslist cards (tag only, show-time).

Uses only Reverb ads already stored in the database (first seen in the last
14 days, as a stand-in for "still listed"): no network calls, nothing sent or
filtered out. Cached 30 minutes like the market value index.
"""
import time
from datetime import datetime, timedelta, timezone

from scrapers import bg_cache

MAX_AGE_DAYS = 14
MIN_GAP_PCT = 15     # only mention Reverb when it's at least this far from the card's price...
MIN_GAP_USD = 50     # ...and by at least this many dollars
_SOURCES = ("FB Marketplace", "Craigslist")
_cache: dict = {"at": 0.0, "rows": {}}


def lowest_reverb(key, rows, now=None):
    """Lowest price in rows[key] = [(iso time, price)] no older than MAX_AGE_DAYS; None if none."""
    try:
        cut = (now or datetime.now(timezone.utc)) - timedelta(days=MAX_AGE_DAYS)
        best = None
        for ts, price in (rows or {}).get(key) or []:
            if not price or price <= 0:
                continue
            if ts:
                t = datetime.fromisoformat(str(ts))
                if t.tzinfo is None:
                    t = t.replace(tzinfo=timezone.utc)
                if t < cut:
                    continue
            if best is None or price < best:
                best = price
        return best
    except Exception:
        return None


def hint_text(source_name, key, price, rows, now=None):
    """'Reverb lowest now: $X' for a Facebook/Craigslist ad whose price differs meaningfully, else None."""
    try:
        if not key or key.endswith(":module") or not price or price <= 0:
            return None
        if not (source_name or "").startswith(_SOURCES):
            return None
        low = lowest_reverb(key, rows, now)
        if low is None:
            return None
        gap = abs(low - price)
        if gap < MIN_GAP_USD or gap * 100 < MIN_GAP_PCT * price:
            return None
        return "Reverb lowest now: ${:,.0f}".format(low)
    except Exception:
        return None


def _load_rows():
    """{model key: [(first_seen, price)]} for recent single, working Reverb ads (cached)."""
    bg_cache.refresh_if_stale(_cache, 1800, _rebuild_rows)
    return _cache["rows"]


def _rebuild_rows() -> None:
    from scrapers import market_value as mv
    from scrapers.enrich import is_accessory_only, is_partial, needs_repair, parse_price
    from scrapers.store import _conn
    cut = (datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)).isoformat()
    with _conn() as conn:
        found = conn.execute(
            "SELECT title, price, description, first_seen FROM seen WHERE source_name LIKE 'Reverb%'"
            " AND first_seen >= ? AND price IS NOT NULL AND duplicate = 0 AND price NOT LIKE 'C$%'", (cut,)).fetchall()
    rows: dict = {}
    for title, price, desc, ts in found:
        if not title or mv._SKIP.search(title) or mv.skip_listing(title) or is_partial(title) \
                or is_accessory_only(title) or needs_repair(title, desc):
            continue
        v = parse_price(price)
        k = mv._key(title) if v and v >= 25 else None
        if k:
            rows.setdefault(k, []).append((ts, v))
    _cache.update(at=time.time(), rows=rows)


def reverb_hint(l):
    """Tag text for a listing dict, or None."""
    try:
        from scrapers.enrich import parse_price
        from scrapers.market_value import _key
        if not (l.get("source_name") or "").startswith(_SOURCES) or not l.get("price"):
            return None
        return hint_text(l.get("source_name"), _key(l.get("title") or ""), parse_price(l.get("price")), _load_rows())
    except Exception:
        return None
