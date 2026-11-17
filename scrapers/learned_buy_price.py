"""Learned buy price (slice 1): from the ads you starred, work out the usual
(median) price you star per model, then list FRESH ads now under that price.

Show-time only: it sends nothing, saves no settings and deletes nothing. It
reads the database read-only. Freshness uses scrapers/freshness.py as it is.
Models need MIN_STARS or more starred ads before we trust their median.
"""
import logging
import statistics
from typing import Optional

logger = logging.getLogger(__name__)

MIN_STARS = 3
MAX_ROWS = 12
CACHE_SECONDS = 300


def medians(starred: list, model_key, parse_price) -> dict:
    """{model_key: median price} for models with MIN_STARS+ starred ads that have a price.
    starred: dicts with title and price (text or number)."""
    by_model: dict = {}
    for r in starred:
        key = model_key(r.get("title"))
        price = parse_price(r.get("price"))
        if key and price and price > 0:
            by_model.setdefault(key, []).append(float(price))
    return {k: statistics.median(v) for k, v in by_model.items() if len(v) >= MIN_STARS}


def under_median(candidates: list, med: dict, model_key, parse_price, is_junk=None) -> list:
    """Candidates priced under their model's median, biggest saving first.
    Skips junk (accessories etc.) when is_junk is given."""
    out = []
    for r in candidates:
        key = model_key(r.get("title"))
        m = med.get(key) if key else None
        price = parse_price(r.get("price"))
        if not m or not price or price <= 0 or price >= m:
            continue
        if is_junk and is_junk(r.get("title")):
            continue
        out.append({"title": r.get("title"), "url": r.get("url"), "source": r.get("source_name"),
                    "price": int(round(price)), "median": int(round(m)), "model": key,
                    "saving_pct": int(round((m - price) / m * 100)), "_row": r})
    out.sort(key=lambda x: (-x["saving_pct"], x["price"]))
    return out


def build_report(limit: int = MAX_ROWS) -> dict:
    """{"models": number of models with a learned price, "rows": [...]}. Never raises."""
    result = {"models": 0, "rows": []}
    try:
        from scrapers import freshness
        from scrapers.enrich import is_accessory_only, model_key, parse_price
        from scrapers.store import _conn
        from datetime import datetime, timedelta, timezone
        cut = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()  # stored times are ISO ("T"), so no datetime('now')
        with _conn() as conn:
            conn.row_factory = None
            starred = [{"title": t, "price": p} for t, p in conn.execute(
                "SELECT title, price FROM seen WHERE favorite = 1 AND price IS NOT NULL").fetchall()]
            med = medians(starred, model_key, parse_price)
            result["models"] = len(med)
            if not med:
                return result
            cols = ("url", "title", "price", "source_name", "seller", "location", "first_seen", "posted_at",
                    "last_seen", "confirmed_live_at", "sold", "pending", "hidden", "description")
            cands = [dict(zip(cols, rec)) for rec in conn.execute(
                "SELECT " + ", ".join(cols) + " FROM seen WHERE favorite = 0 AND hidden = 0 AND duplicate = 0 "
                "AND COALESCE(sold,0) = 0 AND COALESCE(pending,0) = 0 AND price IS NOT NULL "
                "AND url IS NOT NULL AND last_seen >= ?", (cut,)).fetchall()]
        hits = under_median(cands, med, model_key, parse_price, is_accessory_only)
        fresh = set(r["url"] for r in freshness.keep([h["_row"] for h in hits]))
        seen_models = {}
        rows = []
        for h in hits:
            if h["url"] not in fresh:
                continue
            # one row per link; at most 2 per model so one model can't fill the list
            if seen_models.get(h["model"], 0) >= 2:
                continue
            seen_models[h["model"]] = seen_models.get(h["model"], 0) + 1
            h.pop("_row", None)
            rows.append(h)
            if len(rows) >= limit:
                break
        result["rows"] = rows
    except Exception:
        logger.exception("Couldn't build the learned buy price list")
    return result


def cached_report(limit: int = MAX_ROWS) -> dict:
    from scrapers import bg_cache
    return bg_cache.get("health-learned-buy-price", lambda: build_report(limit), CACHE_SECONDS,
                        {"models": 0, "rows": [], "pending": True})
