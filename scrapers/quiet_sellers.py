"""Read-only "Quiet boutique sellers" panel for /health: a seller who has exactly ONE ad ever stored
on a boutique maker (Peluso, Advanced Audio, Vanguard, United, Dachman), where that ad is still
fresh (scrapers/freshness.py, not loosened) and priced under the used value (market_value.value).
Stored data only: no network, no sending, no writes. It only reports."""
import logging
import re
import sqlite3
import threading
import time

logger = logging.getLogger(__name__)
MAKERS = re.compile(r"\b(peluso|advanced audio|vanguard(?: audio)?|united (?:studio|audio)|dachman)\b|\bunited\b", re.I)
MAX_ROWS = 30000
LIMIT = 15
MIN_PRICE = 100
CACHE_SECONDS = 3 * 3600

_cache: dict = {"at": 0.0, "rows": [], "running": False}


def _seller(r) -> str:
    return (r.get("seller") or "").strip().lower()


def find_quiet(ads, value_fn, fresh_fn, skip_fn=None, limit=LIMIT) -> list[dict]:
    """Pure. ads: dicts {title, url, source, seller, price (number)} for EVERY stored ad (any age).
    value_fn(title) -> used value or None. fresh_fn(ad) -> True when the ad passes freshness.
    skip_fn(title) -> True for accessories/cables/parts. Returns [{seller, title, url, source,
    price, value, saving_pct}], biggest saving first."""
    by_seller: dict[str, list[dict]] = {}
    for a in ads or []:
        s = _seller(a)
        if s and MAKERS.search(a.get("title") or ""):
            by_seller.setdefault(s, []).append(a)
    out = []
    for s, group in by_seller.items():
        if len({g.get("url") or g.get("title") for g in group}) != 1:
            continue
        a = group[0]
        try:
            price = a.get("price")
            if not price or price < MIN_PRICE:
                continue
            if skip_fn and skip_fn(a.get("title") or ""):
                continue
            if not fresh_fn(a):
                continue
            v = value_fn(a.get("title"))
            if not v or price >= v:
                continue
        except Exception:
            continue
        out.append({"seller": a.get("seller"), "title": a.get("title"), "url": a.get("url"),
                    "source": a.get("source"), "price": round(price), "value": round(v),
                    "saving_pct": round((v - price) / v * 100)})
    out.sort(key=lambda e: (-e["saving_pct"], e["title"] or ""))
    return out[:limit]


def build_report(db_path) -> list[dict]:
    """Reads the database read-only. [] on any error."""
    own = isinstance(db_path, (str, bytes)) or hasattr(db_path, "__fspath__")
    try:
        from scrapers import freshness, market_value as mv
        from scrapers.enrich import parse_price
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=30) if own else db_path
        try:
            conn.row_factory = sqlite3.Row
            ads = []
            for r in conn.execute(
                    "SELECT * FROM seen WHERE seller IS NOT NULL AND TRIM(seller) != '' AND title IS NOT NULL "
                    "AND url IS NOT NULL ORDER BY first_seen DESC LIMIT ?", (MAX_ROWS,)):
                if not MAKERS.search(r["title"]):
                    continue
                d = dict(r)
                p = d.get("price")
                d["price_num"] = parse_price(p) if p and not str(p).startswith("C$") else None
                d["source"] = d.get("source_name")
                ads.append(d)
            for d in ads:
                d["price"] = d.pop("price_num")
            sig = freshness._first_seen_by_sig()
            return find_quiet(
                ads, lambda t: mv.value(t)[0],
                lambda d: not freshness.why_stale(d, relist_first=sig),
                lambda t: bool(mv._SKIP.search(t) or mv.skip_listing(t)))
        finally:
            if own:
                conn.close()
    except Exception:
        logger.debug("quiet_sellers: report failed", exc_info=True)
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
        threading.Thread(target=work, daemon=True, name="quiet-sellers").start()
    return list(_cache["rows"])
