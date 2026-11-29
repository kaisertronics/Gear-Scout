"""Read-only report for /health: of the recent ads that would show on Home (they pass the
studio-gear check), how many were last re-checked for 'still for sale' more than 24 hours ago
(or never), so a stuck re-check is visible. Stored data only: no network, nothing is written."""
import logging
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

_CACHE_SECS = 900
_DEFAULT = {"total": 0, "stale": 0, "never": 0, "oldest_hours": None}
_cache: dict = {"at": 0.0, "data": dict(_DEFAULT)}
_lock = threading.Lock()


def _parse(ts):
    """ISO text -> aware datetime, or None if missing/malformed. Naive times are read as UTC."""
    if not isinstance(ts, str) or not ts.strip():
        return None
    try:
        d = datetime.fromisoformat(ts.strip().replace("Z", "+00:00"))
    except Exception:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


def summarize(rows, checked_map, now=None, hours=24):
    """rows: listing dicts with "url". checked_map: {url: sold_checked_at text or None}.
    Returns {"total","stale","never","oldest_hours"}. "never" counts ads with no (or unreadable)
    re-check time and is included in "stale". oldest_hours is the age of the oldest real check
    among stale ads (None if there is none). Never raises on a bad item."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    cutoff = now - timedelta(hours=hours)
    total = stale = never = 0
    oldest = None
    checked_map = checked_map or {}
    for r in rows or []:
        try:
            if not isinstance(r, dict):
                continue
            total += 1
            url = r.get("url")
            d = _parse(checked_map.get(url)) if url else None
            if d is None:
                never += 1
                stale += 1
            elif d < cutoff:
                stale += 1
                if oldest is None or d < oldest:
                    oldest = d
        except Exception:
            continue
    oldest_hours = int((now - oldest).total_seconds() // 3600) if oldest is not None else None
    return {"total": total, "stale": stale, "never": never, "oldest_hours": oldest_hours}


def _checked_times(urls, chunk=400):
    """{url: sold_checked_at} from the seen table, read-only. {} on error."""
    from scrapers.store import DB_PATH
    out = {}
    urls = [u for u in urls if u]
    if not urls:
        return out
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=1)
    try:
        for i in range(0, len(urls), chunk):
            part = urls[i:i + chunk]
            q = "SELECT url, sold_checked_at FROM seen WHERE url IN (%s)" % ",".join("?" * len(part))
            for u, t in conn.execute(q, part):
                out[u] = t
    finally:
        conn.close()
    return out


def report(cfg=None, hours=48):
    """Cached 15 minutes. Uses recent first-seen ads that pass the studio-gear check (what Home
    would show). Safe empty summary on any error."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return dict(_cache["data"])
    try:
        # The ads Home actually showed last time (same list freshness_check uses).
        urls = [u for u in open("/data/shown_home.txt").read().split("\n") if u.startswith("http")]
        rows = [{"url": u} for u in dict.fromkeys(urls)]
        data = summarize(rows, _checked_times([r.get("url") for r in rows]))
    except Exception:
        logging.exception("Couldn't build the Home re-check age report")
        return dict(_DEFAULT)
    with _lock:
        _cache.update(at=time.time(), data=data)
    return dict(data)
