"""
"Ads you hid that got cheaper" (show-time only, read-only).

When you hide an ad with the X, Gear Scout stores a key like gid:<id> in the
hidden_keys table with the date. This looks at ads hidden in the last N days
and reports the ones whose price has since dropped 30% or more, so a hide you
made because of the price can be reconsidered. It never unhides or changes
anything.
"""
import re
import sqlite3
from datetime import datetime, timedelta, timezone

CACHE_SECS = 3600
_cache = {"at": 0.0, "rows": [], "busy": False}


def _num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v)
    if "C$" in s:
        return None
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)", s)
    try:
        return float(m.group(1).replace(",", "")) if m else None
    except ValueError:
        return None


def regret_list(conn, days=30, min_drop=0.30, limit=15, now=None):
    """conn: sqlite3 connection. Returns dicts {title, url, old, new, drop_pct,
    hidden_at}, biggest drop first."""
    now = now or datetime.now(timezone.utc)
    cut = (now - timedelta(days=days)).isoformat()
    rows = conn.execute(
        "SELECT key, created FROM hidden_keys WHERE key LIKE 'gid:%' AND created >= ?", (cut,)).fetchall()
    out, done = [], set()
    for key, created in rows:
        gid = key[4:]
        if gid in done:
            continue
        done.add(gid)
        ad = conn.execute("SELECT title, url, price FROM seen WHERE global_id = ?", (gid,)).fetchone()
        if not ad:
            continue
        title, url, price_txt = ad
        hist = [(at, v) for at, v in conn.execute(
            "SELECT at, value FROM price_history WHERE global_id = ? AND value IS NOT NULL AND value > 0"
            " ORDER BY at, rowid", (gid,)).fetchall()]
        if not hist:
            continue
        before = [v for at, v in hist if at and at <= created]
        old = before[-1] if before else hist[0][1]
        new = hist[-1][1]
        if old < 25 or new <= 0:
            continue
        drop = (old - new) / old
        if drop >= min_drop:
            out.append({"title": title or "(untitled)", "url": url, "old": round(old), "new": round(new),
                        "drop_pct": round(drop * 100), "hidden_at": created})
    out.sort(key=lambda d: -d["drop_pct"])
    return out[:limit]


def cached_regret(db_path):
    """Page-safe: returns the last result at once, refreshes in a background thread."""
    import threading
    import time

    def work():
        conn = None
        try:
            conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=5)
            _cache["rows"] = regret_list(conn)
        except Exception:
            pass
        finally:
            if conn is not None:
                conn.close()
            _cache["at"] = time.time()
            _cache["busy"] = False

    if not _cache["busy"] and time.time() - _cache["at"] > CACHE_SECS:
        _cache["busy"] = True
        threading.Thread(target=work, daemon=True).start()
    return _cache["rows"]
