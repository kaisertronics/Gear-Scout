"""
Falling-market watch (show-time only): starred models whose used value fell
15%+ over the last 30 days.

Gear Scout does not store a dated "used value" history per model, so this uses
the dated ad records in the `seen` table (each ad has a first_seen date):
  new value = middle asking price of the model's ads first seen in the last 30 days
  old value = middle asking price of the model's ads first seen 31-120 days ago
Each side needs MIN_N ads, so thin data never shows a drop. Reads only.
"""
import re
import sqlite3
import statistics
from datetime import datetime, timedelta, timezone

MIN_N = 3
DROP_PCT = 15
RECENT_DAYS = 30
OLD_DAYS = 120


_cache = {"at": 0.0, "rows": [], "busy": False}
CACHE_SECS = 6 * 3600


def cached_falling(db_path):
    """Page-safe version: returns the last result at once and refreshes it in a
    background thread (the full scan takes several seconds)."""
    import threading
    import time

    def work():
        try:
            _cache["rows"] = falling_models(db_path)
            _cache["at"] = time.time()
        except Exception:
            _cache["at"] = time.time()
        finally:
            _cache["busy"] = False

    if not _cache["busy"] and time.time() - _cache["at"] > CACHE_SECS:
        _cache["busy"] = True
        threading.Thread(target=work, daemon=True).start()
    return _cache["rows"]


def falling_models(db, now=None, min_drop=DROP_PCT):
    """db: a sqlite3 connection or a path. Returns a list of dicts
    {model, old, new, drop_pct, old_n, new_n}, biggest drop first."""
    from scrapers import market_value as mv
    from scrapers.enrich import parse_price
    own = isinstance(db, (str, bytes)) or hasattr(db, "__fspath__")
    conn = sqlite3.connect(db) if own else db
    try:
        now = now or datetime.now(timezone.utc)
        recent_cut = (now - timedelta(days=RECENT_DAYS)).isoformat()
        old_cut = (now - timedelta(days=OLD_DAYS)).isoformat()
        stars = {}
        for (title,) in conn.execute("SELECT title FROM seen WHERE favorite = 1 AND title IS NOT NULL").fetchall():
            k = mv._key(title)
            if k and k not in stars:
                stars[k] = re.sub(r"\s+", " ", title).strip()
        if not stars:
            return []
        recent, old = {}, {}
        seen_ads = set()
        rows = conn.execute(
            "SELECT title, price, first_seen FROM seen WHERE first_seen >= ? AND price IS NOT NULL"
            " AND duplicate = 0 AND price NOT LIKE 'C$%'", (old_cut,)).fetchall()
        for title, price, first in rows:
            if not title or not first or mv._SKIP.search(title) or mv.skip_listing(title):
                continue
            k = mv._key(title)
            if k not in stars:
                continue
            v = parse_price(price)
            if not v or v < 25:
                continue
            ad = (re.sub(r"\s+", " ", title.lower()).strip(), round(v))
            if ad in seen_ads:
                continue
            seen_ads.add(ad)
            (recent if first >= recent_cut else old).setdefault(k, []).append(v)
        out = []
        for k, title in stars.items():
            r, o = recent.get(k, []), old.get(k, [])
            if len(r) < MIN_N or len(o) < MIN_N:
                continue
            new_v, old_v = statistics.median(r), statistics.median(o)
            if old_v <= 0:
                continue
            pct = (old_v - new_v) / old_v * 100
            if pct >= min_drop:
                out.append({"model": title, "old": round(old_v), "new": round(new_v),
                            "drop_pct": round(pct), "old_n": len(o), "new_n": len(r)})
        out.sort(key=lambda d: -d["drop_pct"])
        return out
    finally:
        if own:
            conn.close()
