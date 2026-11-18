"""Near-miss shelf: fresh ads from the makers the owner stars most that are
30-49% under their used value, just short of the Best-deals line (50%).
Show-time only and read-only: it sends nothing, saves nothing, changes no
Best-deals rule or setting. Freshness uses scrapers/freshness.py as it is.
"""
import logging

logger = logging.getLogger(__name__)

MIN_PCT = 30
MAX_PCT = 49
MAX_ROWS = 10
PER_MODEL = 2
CACHE_SECONDS = 300


def pick(cands: list, brands, brand_of, parse_price, judge, is_junk=None) -> list:
    """Candidates from the starred makers that are MIN_PCT..MAX_PCT under used
    value, biggest saving first. Pure: helpers are passed in so tests can fake them."""
    out = []
    for r in cands:
        title = r.get("title")
        brand = brand_of(title)
        if not brand or brand not in brands:
            continue
        price = parse_price(r.get("price"))
        if not price or price <= 0:
            continue
        if is_junk and is_junk(r):
            continue
        j = judge(title, float(price)) or {}
        pct, used = j.get("pct"), j.get("used")
        if not used or pct is None or pct < MIN_PCT or pct > MAX_PCT:
            continue
        out.append({"title": title, "url": r.get("url"), "source": r.get("source_name"),
                    "price": int(round(price)), "used": int(round(used)), "saving_pct": int(pct),
                    "brand": brand, "_row": r})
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
        rows.append({k: v for k, v in h.items() if k != "_row"})
        if len(rows) >= limit:
            break
    return rows


def build_report(limit: int = MAX_ROWS) -> dict:
    """{"rows": [...], "brands": [...]}. Never raises."""
    result = {"rows": [], "brands": []}
    try:
        from scrapers import freshness, starred_arrivals
        from scrapers.enrich import (canonical_brand, is_accessory_only, is_not_audio, is_partial, model_key,
                                     needs_repair, parse_price, title_says_sold)
        from scrapers.market_value import judge
        from scrapers.store import _conn
        from datetime import datetime, timedelta, timezone
        cut = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()  # stored times are ISO ("T")
        with _conn() as conn:
            conn.row_factory = None
            stars = [r[0] for r in conn.execute("SELECT title FROM seen WHERE favorite = 1") if r[0]]
            names = [b for b, _ in starred_arrivals.top_brands(stars)]
            result["brands"] = names
            if not names:
                return result
            cols = ("url", "title", "price", "source_name", "seller", "location", "first_seen", "posted_at",
                    "last_seen", "confirmed_live_at", "sold", "pending", "hidden", "description")
            cands = [dict(zip(cols, rec)) for rec in conn.execute(
                "SELECT " + ", ".join(cols) + " FROM seen WHERE hidden = 0 AND duplicate = 0 AND favorite = 0 "
                "AND COALESCE(sold,0) = 0 AND COALESCE(pending,0) = 0 AND price IS NOT NULL "
                "AND url LIKE 'http%' AND last_seen >= ?", (cut,)).fetchall()]

        def junk(r):
            t = r.get("title") or ""
            return bool(title_says_sold(t) or is_accessory_only(t) or is_partial(t) or is_not_audio(t)
                        or needs_repair(t, r.get("description")))

        # cheap checks first (starred maker, normal freshness) so the slower price judge runs on few ads
        mine = [r for r in cands if canonical_brand(r.get("title")) in set(names)]
        mine = freshness.keep(mine)
        hits = pick(mine, set(names), canonical_brand, parse_price, judge, junk)
        fresh = set(h["url"] for h in hits)
        result["rows"] = limit_rows(hits, fresh, model_key, limit)
    except Exception:
        logger.exception("Couldn't build the near-miss shelf")
    return result


def cached_report(limit: int = MAX_ROWS) -> dict:
    from scrapers import bg_cache
    return bg_cache.get("health-near-miss", lambda: build_report(limit), CACHE_SECONDS,
                        {"rows": [], "brands": [], "pending": True})
