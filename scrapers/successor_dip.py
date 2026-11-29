"""Read-only report for /health: "Successor dip watch". A small hand-kept list of old/new model pairs.
For each OLD model we compare the median asking price of ads first seen in the last 30 days against
the 30 days before that. If the recent median is 5%+ lower (and each window has at least 3 priced
ads), the old model is "dipping since the new one came out". Stored data only: no network, nothing is
written, sent, hidden or changed."""
import logging
import sqlite3
import statistics
import threading
import time
from datetime import datetime, timedelta, timezone

_CACHE_SECS = 3600
_cache: dict = {"at": 0.0, "data": []}
_lock = threading.Lock()

MIN_ADS = 3        # priced ads needed in EACH 30-day window
MIN_DROP = 0.05    # recent median must be at least 5% lower

# (label, old-model search words, new-model search words). Hand-kept; add pairs freely.
# Ads whose title also matches the new model's words are not counted as the old model.
PAIRS = [
    ("Apollo Twin MkII to Twin X", "apollo twin mkii", "apollo twin x"),
    ("Apollo x8 to x8 Gen 2", "apollo x8", "apollo x8 gen 2"),
    ("Scarlett 2i2 3rd Gen to 4th Gen", "scarlett 2i2 3rd", "scarlett 2i2 4th"),
    ("Shure SM7B to SM7dB", "shure sm7b", "sm7db"),
    ("Rode NT1-A to NT1 5th Gen", "rode nt1-a", "nt1 5th"),
    ("Audient iD14 MkI to MkII", "audient id14", "id14 mkii"),
    ("Warm Audio WA-87 R1 to R2", "wa-87 r1", "wa-87 r2"),
    ("Genelec 8030A to 8030C", "genelec 8030a", "genelec 8030c"),
    ("Adam Audio A7X to A7V", "adam a7x", "adam a7v"),
]


def _day(s):
    try:
        d = datetime.fromisoformat(s)
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _price(p):
    try:
        from scrapers.enrich import parse_price
        v = parse_price(p) if isinstance(p, str) else (float(p) if p is not None else None)
    except Exception:
        return None
    return v if v and v > 0 else None


def find(pairs, rows, now=None, days=30):
    """rows: [{"title","price","first_seen"}]. Returns one dict per pair:
    {"label","status","recent","before","recent_n","before_n","drop_pct"} where status is
    "dip" (recent median 5%+ lower), "ok", or "thin" (fewer than 3 priced ads in a window).
    Never raises on a bad row."""
    from scrapers.base import fix_brand_spelling
    from scrapers.telex import term_matcher
    now = now or datetime.now(timezone.utc)
    t1 = now - timedelta(days=days)
    t2 = now - timedelta(days=2 * days)
    out = []
    for label, old, new in pairs or []:
        recent, before = [], []
        try:
            mo, mn = term_matcher(old), term_matcher(new)
        except Exception:
            continue
        for r in rows or []:
            try:
                title = fix_brand_spelling((r.get("title") or "").lower())
                d = _day(r.get("first_seen"))
                p = _price(r.get("price"))
                if d is None or p is None or d < t2 or d > now:
                    continue
                if not mo(title) or mn(title):
                    continue
                (recent if d >= t1 else before).append(p)
            except Exception:
                continue
        row = {"label": label, "status": "thin", "recent": None, "before": None,
               "recent_n": len(recent), "before_n": len(before), "drop_pct": None}
        if len(recent) >= MIN_ADS and len(before) >= MIN_ADS:
            a, b = statistics.median(recent), statistics.median(before)
            row.update(recent=round(a), before=round(b), drop_pct=round((b - a) / b * 100, 1))
            row["status"] = "dip" if b > 0 and (b - a) / b >= MIN_DROP else "ok"
        out.append(row)
    return out


def report(cfg=None, days=30):
    """Cached 1 hour. Reads ad titles/prices first seen in the last 60 days (sold ones too: they
    still show what sellers asked). [] on any error."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        from scrapers.store import _conn
        since = (datetime.now(timezone.utc) - timedelta(days=2 * days)).isoformat()
        with _conn() as conn:
            conn.row_factory = sqlite3.Row
            rows = [dict(r) for r in conn.execute(
                """SELECT title, price, first_seen FROM seen WHERE first_seen >= ?
                   AND COALESCE(hidden, 0) = 0 AND COALESCE(duplicate, 0) = 0""", (since,)).fetchall()]
        data = find(PAIRS, rows, days=days)
    except Exception:
        logging.exception("Couldn't build the successor dip watch")
        return []
    with _lock:
        _cache.update(at=time.time(), data=data)
    return data
