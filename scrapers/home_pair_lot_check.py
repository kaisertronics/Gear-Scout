"""Read-only report for /health: recent ads that would show on Home (they pass the studio-gear
check) whose title says it is a pair, a lot or a set of 2, so the price may cover more than one
unit. Stored data only: no network, nothing is written, nothing is hidden or changed."""
import logging
import re
import threading
import time
from datetime import datetime, timedelta, timezone

_RX = re.compile(
    r"(?<![a-z0-9])(?:stereo\s+pair|matched\s+pair|pair|pairs|lot|set\s+of\s+2|2\s*x|x\s*2)(?![a-z0-9])"
    r"|\(\s*2\s*\)", re.I)

_CACHE_SECS = 900
_cache: dict = {"at": 0.0, "data": []}
_lock = threading.Lock()


def find(rows, limit=30):
    """rows: listing dicts with "title", "price", "source_name". Returns
    [{"title","price","source"}] (deduped by title, first `limit`). Never raises on a bad item."""
    out = []
    seen = set()
    for r in rows or []:
        try:
            t = r.get("title") if isinstance(r, dict) else None
            if not isinstance(t, str) or not t.strip():
                continue
            key = t.lower().strip()
            if key in seen:
                continue
            seen.add(key)
            if _RX.search(t):
                p = r.get("price")
                out.append({"title": t.strip(), "price": p if p is not None else "",
                            "source": r.get("source_name") or ""})
                if len(out) >= limit:
                    break
        except Exception:
            continue
    return out


def report(cfg=None, hours=48):
    """Cached 15 minutes. Uses recent first-seen ads that pass the studio-gear check (what Home
    would show). [] on any error."""
    with _lock:
        if time.time() - _cache["at"] < _CACHE_SECS:
            return _cache["data"]
    try:
        from scrapers import wanted
        from scrapers import non_audio_report
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        rows = [r for r in wanted.recent_rows(days=3)
                if (r.get("first_seen") or "") >= cutoff and not non_audio_report.reason(r)]
        data = find(rows)
    except Exception:
        logging.exception("Couldn't build the Home pair/lot check")
        return []
    with _lock:
        _cache.update(at=time.time(), data=data)
    return data
