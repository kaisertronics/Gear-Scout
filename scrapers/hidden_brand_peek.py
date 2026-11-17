"""Hidden-brand bargain peek: fresh ads from brands you usually hide that are
60%+ under their used value. Show-time only: it sends nothing, unhides nothing,
saves nothing and deletes nothing. The database is read-only here, and
freshness uses scrapers/freshness.py exactly as it is.
"""
import logging

logger = logging.getLogger(__name__)

MIN_PCT = 60
MAX_ROWS = 10
PER_MODEL = 2
CACHE_SECONDS = 300


def pick(cands: list, brands, brand_of, parse_price, judge, is_junk=None) -> list:
    """Candidates from hidden brands that are MIN_PCT+ under used value, biggest
    saving first. Pure: all helpers are passed in so tests can fake them."""
    out = []
    for r in cands:
        title = r.get("title")
        brand = brand_of(title)
        if not brand or brand not in brands:
            continue
        price = parse_price(r.get("price"))
        if not price or price <= 0:
            continue
        if is_junk and is_junk(title):
            continue
        j = judge(title, float(price)) or {}
        pct, used = j.get("pct"), j.get("used")
        if not used or pct is None or pct < MIN_PCT or j.get("kind") not in ("deal", "too_good"):
            continue
        out.append({"title": title, "url": r.get("url"), "source": r.get("source_name"),
                    "price": int(round(price)), "used": int(round(used)), "saving_pct": int(pct),
                    "brand": brand, "model": r.get("_model"), "_row": r})
    out.sort(key=lambda x: (-x["saving_pct"], x["price"]))
    return out


def limit_rows(hits: list, fresh_urls: set, model_key, limit: int = MAX_ROWS) -> list:
    """Keep fresh hits only, at most PER_MODEL per brand-model, up to limit."""
    count: dict = {}
    rows = []
    for h in hits:
        if h["url"] not in fresh_urls:
            continue
        key = (h["brand"], model_key(h["title"]) or h["title"])
        if count.get(key, 0) >= PER_MODEL:
            continue
        count[key] = count.get(key, 0) + 1
        rows.append({k: v for k, v in h.items() if k not in ("_row", "model")})
        if len(rows) >= limit:
            break
    return rows


def build_report(limit: int = MAX_ROWS) -> dict:
    """{"rows": [...]}. Never raises."""
    result = {"rows": []}
    try:
        from scrapers import freshness
        from scrapers.enrich import canonical_brand, is_accessory_only, model_key, parse_price
        from scrapers.hidden_brands import usually_hidden_brands
        from scrapers.market_value import judge
        from scrapers.store import _conn
        brands = usually_hidden_brands()
        if not brands:
            return result
        from datetime import datetime, timedelta, timezone
        cut = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()  # stored times are ISO ("T"), so no datetime('now')
        with _conn() as conn:
            conn.row_factory = None
            cols = ("url", "title", "price", "source_name", "seller", "location", "first_seen", "posted_at",
                    "last_seen", "confirmed_live_at", "sold", "pending", "hidden", "description")
            cands = [dict(zip(cols, rec)) for rec in conn.execute(
                "SELECT " + ", ".join(cols) + " FROM seen WHERE hidden = 0 AND duplicate = 0 "
                "AND COALESCE(sold,0) = 0 AND COALESCE(pending,0) = 0 AND price IS NOT NULL "
                "AND url IS NOT NULL AND last_seen >= ?", (cut,)).fetchall()]
        hits = pick(cands, brands, canonical_brand, parse_price, judge, is_accessory_only)
        fresh = set(r["url"] for r in freshness.keep([h["_row"] for h in hits]))
        result["rows"] = limit_rows(hits, fresh, model_key, limit)
    except Exception:
        logger.exception("Couldn't build the hidden-brand bargain peek")
    return result


def cached_report(limit: int = MAX_ROWS) -> dict:
    from scrapers import bg_cache
    return bg_cache.get("health-hidden-brand-peek", lambda: build_report(limit), CACHE_SECONDS,
                        {"rows": [], "pending": True})
