"""Read-only "Lowest price in a year" panel for /health: a starred model where a CURRENT ad is
cheaper than every other price stored for that model (other ads' prices and their stored price
changes, up to a year back). Stored data only: no network, no sending, no writes. It only reports.

The model behind an ad is worked out with market_value._key(title), like falling_market.py."""
import logging
import re
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)
DAYS = 365
CURRENT_DAYS = 3         # an ad counts as "current" if it was still seen this recently
MIN_ADS = 4              # need this many different ads of the model, or "lowest" means nothing
MIN_PRICE = 25
MAX_ROWS = 20000
LIMIT = 15
CACHE_SECONDS = 6 * 3600

_cache: dict = {"at": 0.0, "rows": [], "running": False}


def find_lowest(ads, stars, key_fn, min_ads=MIN_ADS, limit=LIMIT) -> list[dict]:
    """Pure. ads: dicts {title, url, source, price (current number), low (cheapest stored number
    for this ad, incl. its price changes), current (bool)}. stars: set of model keys. key_fn(title)
    -> model key or None. Returns [{model, title, url, source, price, prev_low, n_ads, saving_pct}],
    biggest saving first. A current ad is flagged only if its price is strictly below the cheapest
    stored price of every OTHER ad of the model."""
    by_model: dict[str, list[dict]] = {}
    for a in ads or []:
        try:
            k = key_fn(a.get("title"))
            if k and k in stars and a.get("price"):
                by_model.setdefault(k, []).append(a)
        except Exception:
            continue
    out = []
    for k, group in by_model.items():
        if len(group) < min_ads:
            continue
        best = None
        for a in group:
            if not a.get("current"):
                continue
            others = [b.get("low") or b["price"] for b in group if b is not a]
            prev = min(others)
            if a["price"] < prev and (best is None or a["price"] < best[0]["price"]):
                best = (a, prev)
        if best:
            a, prev = best
            out.append({"model": re.sub(r"\s+", " ", a.get("title") or "").strip(), "title": a.get("title"),
                        "url": a.get("url"), "source": a.get("source"), "price": round(a["price"]),
                        "prev_low": round(prev), "n_ads": len(group),
                        "saving_pct": round((prev - a["price"]) / prev * 100)})
    out.sort(key=lambda e: (-e["saving_pct"], e["model"]))
    return out[:limit]


def build_report(db_path, now=None) -> list[dict]:
    """Reads the database read-only. [] on any error. db_path may also be an open connection
    (used by the tests)."""
    own = isinstance(db_path, (str, bytes)) or hasattr(db_path, "__fspath__")
    try:
        from scrapers import market_value as mv
        from scrapers.enrich import parse_price
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=30) if own else db_path
        try:
            now = now or datetime.now(timezone.utc)
            since = (now - timedelta(days=DAYS)).isoformat()
            cur_cut = (now - timedelta(days=CURRENT_DAYS)).isoformat()
            stars = {}
            for (t,) in conn.execute("SELECT title FROM seen WHERE favorite = 1 AND title IS NOT NULL"):
                k = mv._key(t)
                if k:
                    stars[k] = 1
            if not stars:
                return []
            lows = {}
            try:
                for gid, v in conn.execute(
                        "SELECT global_id, MIN(value) FROM price_history WHERE value >= ? AND at >= ? "
                        "GROUP BY global_id", (MIN_PRICE, since)):
                    lows[gid] = v
            except sqlite3.Error:
                pass
            ads = []
            for gid, title, price, url, src, last, first, sold in conn.execute(
                    "SELECT global_id, title, price, url, source_name, last_seen, first_seen, sold FROM seen "
                    "WHERE first_seen >= ? AND price IS NOT NULL AND COALESCE(duplicate, 0) = 0 "
                    "AND price NOT LIKE 'C$%' AND url IS NOT NULL ORDER BY first_seen DESC LIMIT ?",
                    (since, MAX_ROWS)):
                if not title or mv._SKIP.search(title) or mv.skip_listing(title):
                    continue
                v = parse_price(price)
                if not v or v < MIN_PRICE:
                    continue
                cur = (not sold) and (last or first or "") >= cur_cut
                ads.append({"title": title, "url": url, "source": src, "price": v,
                            "low": min(v, lows.get(gid) or v), "current": cur})
            return find_lowest(ads, set(stars), mv._key)
        finally:
            if own:
                conn.close()
    except Exception:
        logger.debug("lowest_price: report failed", exc_info=True)
        return []


def cached_report(db_path) -> list[dict]:
    """What the Health page shows. Never blocks: built in a background thread at most every
    CACHE_SECONDS; until it's ready, nothing shows."""
    if not _cache["running"] and time.time() - _cache["at"] > CACHE_SECONDS:
        _cache["running"] = True

        def work():
            try:
                _cache["rows"] = build_report(db_path)
            except Exception:
                pass
            finally:
                _cache["at"] = time.time()
                _cache["running"] = False
        threading.Thread(target=work, daemon=True, name="lowest-price").start()
    return list(_cache["rows"])
