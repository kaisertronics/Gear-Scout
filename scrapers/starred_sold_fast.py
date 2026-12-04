"""Starred ads that sold fast (item 466): one muted line on Favorites.

Counts starred ads marked sold within 3 days of being starred, by site. Stored data only:
read-only query, no network, no writes, never raises. The database read runs in one background
thread and the answer is kept in memory for 10 minutes; cached_line() only looks in memory and
returns "" until the first background run is done, so the page never waits.
"""
from __future__ import annotations

import re
import threading
import time
from datetime import datetime, timezone
from typing import Optional

WINDOW_DAYS = 3
TTL = 600
_SITES = (("Facebook", r"^(?:FB\b|Facebook)"), ("Reverb", r"^Reverb"), ("eBay", r"^eBay"),
          ("Craigslist", r"^Craigslist"), ("OfferUp", r"^OfferUp"), ("Kijiji", r"^Kijiji"))

_lock = threading.Lock()
_cache = {"at": 0.0, "line": "", "ok": False}
_busy = [False]


def _ts(v) -> Optional[datetime]:
    if not v:
        return None
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except Exception:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _site(source_name) -> str:
    s = (source_name or "").strip()
    for name, pat in _SITES:
        if re.match(pat, s, re.I):
            return name
    return re.split(r"\s+[—–-]\s+", s, maxsplit=1)[0].strip() or "Other"


def compute(conn) -> Optional[dict]:
    """{"total": n, "by_site": {site: n}} or None when there are no such cases."""
    try:
        rows = conn.execute(
            "SELECT source_name, starred_at, sold_at FROM seen"
            " WHERE COALESCE(favorite, 0) = 1 AND COALESCE(sold, 0) = 1"
            " AND starred_at IS NOT NULL AND sold_at IS NOT NULL").fetchall()
        by_site: dict = {}
        for r in rows:
            a, b = _ts(r[1]), _ts(r[2])
            if not a or not b:
                continue
            gap = (b - a).total_seconds() / 86400.0
            if 0 <= gap <= WINDOW_DAYS:
                s = _site(r[0])
                by_site[s] = by_site.get(s, 0) + 1
        total = sum(by_site.values())
        return {"total": total, "by_site": by_site} if total >= 1 else None
    except Exception:
        return None


def line(conn) -> str:
    try:
        d = compute(conn)
        if not d:
            return ""
        parts = [f"{s} {n}" for s, n in sorted(d["by_site"].items(), key=lambda kv: (-kv[1], kv[0]))]
        n = d["total"]
        return (f"{n} of your starred ads sold within {WINDOW_DAYS} days of you starring "
                f"{'it' if n == 1 else 'them'} ({', '.join(parts)}).")
    except Exception:
        return ""


def _refresh():
    try:
        import sqlite3
        from scrapers.store import DB_PATH
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=10)
        try:
            text = line(conn)
        finally:
            conn.close()
        with _lock:
            _cache.update(at=time.time(), line=text, ok=True)
    except Exception:
        import logging
        logging.exception("starred sold fast refresh")
        with _lock:
            _cache["at"] = time.time()  # don't retry in a tight loop
    finally:
        _busy[0] = False


def _kick():
    with _lock:
        if _busy[0]:
            return
        _busy[0] = True
    threading.Thread(target=_refresh, name="starred-sold-fast", daemon=True).start()


def cached_line() -> str:
    """Memory only. Starts a background refresh when the copy is older than TTL."""
    try:
        if time.time() - _cache["at"] >= TTL:  # "at" is also set after a failed run, so no retry loop
            _kick()
        return _cache["line"] if _cache["ok"] else ""
    except Exception:
        return ""
