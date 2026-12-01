"""Read-only report for /health: model keys (from enrich.model_key) that look too coarse, meaning
five or more stored ads share one key but the prices run five times apart or more, so two or more
different products may be getting lumped together. Stored data only: no network, nothing is
written, hidden or changed."""
import logging
import sqlite3
import threading
import time

_CACHE_SECS = 900
_cache: dict = {"at": 0.0, "data": []}
_lock = threading.Lock()


def _price(v):
    try:
        p = float(v)
    except (TypeError, ValueError):
        return None
    return p if p > 0 else None


def find(rows, key_of=None, limit=20, min_ads=5, ratio=5.0):
    """rows: listing dicts with "title", "price". Returns up to `limit` of the most common keys
    (most ads first) as [{"key","count","low","high","example"}] where count >= min_ads and
    high >= ratio * low (prices <= 0 or missing ignored). Never raises on a bad item."""
    if key_of is None:
        from scrapers.enrich import model_key as key_of
    groups: dict = {}
    for r in rows or []:
        try:
            t = r.get("title") if isinstance(r, dict) else None
            if not isinstance(t, str) or not t.strip():
                continue
            p = _price(r.get("price"))
            if p is None:
                continue
            k = key_of(t)
            if not k:
                continue
            g = groups.setdefault(k, {"key": k, "count": 0, "low": p, "high": p, "example": t.strip()})
            g["count"] += 1
            if p < g["low"]:
                g["low"] = p
            if p > g["high"]:
                g["high"] = p
        except Exception:
            continue
    out = [g for g in groups.values() if g["count"] >= min_ads and g["high"] >= ratio * g["low"]]
    out.sort(key=lambda g: (-g["count"], g["key"]))
    return out[:limit]


def report(cfg=None):
    """Cached 15 minutes. Reads every stored listing's title and price. [] on any error."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        from scrapers.store import _conn
        with _conn() as conn:
            conn.row_factory = sqlite3.Row
            rows = [dict(r) for r in conn.execute(
                "SELECT title, price FROM seen WHERE title IS NOT NULL AND price IS NOT NULL AND price > 0").fetchall()]
        data = find(rows)
    except Exception:
        logging.exception("Couldn't build the model-key check")
        return []
    with _lock:
        _cache.update(at=time.time(), data=data)
    return data
