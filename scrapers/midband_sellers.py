"""Mid-band seller digest for /sellers: private sellers who have at least one ad priced
$900-$1,000 that Gear Scout first saw in the last 7 days. Saved listings only (no network,
no sending, no writes). Freshness uses scrapers/freshness.py unchanged; shops/dealers and
accessory/junk titles are left out."""
import logging
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)
LOW, HIGH = 900, 1000
DAYS = 7
MAX_ROWS = 5000
CACHE_SECONDS = 600

_cache: dict = {"at": 0.0, "rows": []}
_lock = threading.Lock()


def _price(v):
    try:
        from scrapers.enrich import parse_price
        if v is None or str(v).startswith("C$"):
            return None
        return parse_price(v) if not isinstance(v, (int, float)) else float(v)
    except Exception:
        return None


_SHOP_SITES = ("vintage king", "guitar center", "sweetwater", "alto music", "long & mcquade",
               "rudy", "perfect circuit")


def is_shop(ad: dict) -> bool:
    """Shops/dealers: ads from a dealer's own site, Reverb Brand New / B-Stock ads, or titles that read like a shop's sale ad."""
    try:
        src = str(ad.get("source_name") or "").lower()
        if any(src.startswith(s) for s in _SHOP_SITES):
            return True
        from scrapers.shop_fold import is_shop_listing
        from scrapers.shop_ad_tag import looks_like_shop_ad
        return bool(is_shop_listing(ad) or looks_like_shop_ad(ad.get("title"), ad.get("description") or ""))
    except Exception:
        return False


def find_midband(ads, fresh_fn, skip_fn=None, shop_fn=is_shop, now=None, low=LOW, high=HIGH, days=DAYS) -> list[dict]:
    """Pure. ads: dicts from the seen table (title, url, price, source_name, seller, first_seen...).
    Returns [{seller, source, count, ads: [{title, url, price}]}], most ads first."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    groups: dict = {}
    for a in ads or []:
        try:
            seller = (a.get("seller") or "").strip()
            if not seller or not a.get("url") or not a.get("title"):
                continue
            p = _price(a.get("price"))
            if p is None or not (low <= p <= high):
                continue
            fs = freshness_ts(a.get("first_seen"))
            if not fs or fs < cutoff:
                continue
            if a.get("duplicate") or a.get("hidden"):
                continue
            if shop_fn and shop_fn(a):
                continue
            if skip_fn and skip_fn(a.get("title") or ""):
                continue
            if not fresh_fn(a):
                continue
        except Exception:
            continue
        src = a.get("source_name") or a.get("source") or ""
        g = groups.setdefault((seller.lower(), src.lower()), {"seller": seller, "source": src, "ads": []})
        if any(x["url"] == a["url"] for x in g["ads"]):
            continue
        g["ads"].append({"title": a["title"], "url": a["url"], "price": round(p), "first_seen": str(a.get("first_seen") or "")})
    out = []
    for g in groups.values():
        g["ads"].sort(key=lambda x: x["first_seen"], reverse=True)
        g["count"] = len(g["ads"])
        out.append(g)
    out.sort(key=lambda g: (-g["count"], g["seller"].lower()))
    return out


def freshness_ts(v):
    try:
        d = datetime.fromisoformat(str(v))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def build_report(db) -> list[dict]:
    """db: a path or an open sqlite3 connection (read only). [] on any error."""
    own = isinstance(db, (str, bytes)) or hasattr(db, "__fspath__")
    try:
        from scrapers import freshness, market_value as mv
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=30) if own else db
        try:
            conn.row_factory = sqlite3.Row
            since = (datetime.now(timezone.utc) - timedelta(days=DAYS)).isoformat()
            ads = [dict(r) for r in conn.execute(
                "SELECT * FROM seen WHERE seller IS NOT NULL AND TRIM(seller) != '' AND title IS NOT NULL "
                "AND url IS NOT NULL AND first_seen >= ? ORDER BY first_seen DESC LIMIT ?", (since, MAX_ROWS))]
            ads = [a for a in ads if _price(a.get("price")) is not None and LOW <= _price(a.get("price")) <= HIGH]
            sig = freshness._first_seen_by_sig() if ads else {}
            return find_midband(
                ads, lambda d: not freshness.why_stale(d, relist_first=sig),
                lambda t: bool(mv._SKIP.search(t) or mv.skip_listing(t)))
        finally:
            if own:
                conn.close()
    except Exception:
        logger.debug("midband_sellers: report failed", exc_info=True)
        return []


def cached_report(db_path) -> list[dict]:
    """Rebuilt at most every 10 minutes; otherwise the saved answer comes straight back."""
    with _lock:
        if time.time() - _cache["at"] <= CACHE_SECONDS:
            return list(_cache["rows"])
        _cache["at"] = time.time()
    rows = build_report(db_path)
    with _lock:
        _cache["rows"] = rows
    return list(rows)
