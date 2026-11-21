"""Which weekday each maker's ads most often first appear, and most often drop price.
Stored data only. The page does a memory lookup (lookup()); the numbers are built
by a background thread started lazily on the first request, at most every 30 min.
Any failure just means no line is shown."""
from __future__ import annotations

import threading
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

MIN_SAMPLES = 8
MIN_SHARE = 0.30
REFRESH_SECONDS = 1800
_DAYS = ["Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays", "Saturdays", "Sundays"]

_state: dict = {"val": None, "at": 0.0, "running": False}
_lock = threading.Lock()


def _weekday(s) -> Optional[int]:
    try:
        d = datetime.fromisoformat(str(s or "").replace("Z", "+00:00"))
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(ZoneInfo("America/Los_Angeles")).weekday()  # the owner's weekday, not the server's (UTC)
    except Exception:
        return None


def _top(counter: Counter) -> Optional[str]:
    n = sum(counter.values())
    if n < MIN_SAMPLES:
        return None
    day, c = counter.most_common(1)[0]
    if c / n < MIN_SHARE:
        return None
    return _DAYS[day]


def summarize(rows) -> dict:
    """Pure. rows = iterable of (brand, first_seen, price_dropped_at or None).
    Returns {brand: {"posts": "Tuesdays"|None, "drops": "Fridays"|None, "text": str}}."""
    posts: dict = {}
    drops: dict = {}
    for brand, fs, dropped in rows:
        if not brand:
            continue
        w = _weekday(fs)
        if w is not None:
            posts.setdefault(brand, Counter())[w] += 1
        if dropped:
            w = _weekday(dropped)
            if w is not None:
                drops.setdefault(brand, Counter())[w] += 1
    out = {}
    for b in set(posts) | set(drops):
        p = _top(posts[b]) if b in posts else None
        d = _top(drops[b]) if b in drops else None
        parts = []
        if p:
            parts.append(f"usually posts {p}")
        if d:
            parts.append(f"drops price {d}")
        if parts:
            out[b] = {"posts": p, "drops": d, "text": ", ".join(parts)}
    return out


def _compute() -> dict:
    from scrapers.enrich import canonical_brand
    from scrapers.store import _conn
    with _conn() as conn:
        raw = conn.execute(
            "SELECT title, first_seen, CASE WHEN previous_price IS NOT NULL AND previous_price != '' "
            "THEN price_dropped_at END FROM seen WHERE title IS NOT NULL AND first_seen IS NOT NULL").fetchall()
    return summarize((canonical_brand(t), fs, dr) for t, fs, dr in raw)


def _worker() -> None:
    try:
        val = _compute()
        with _lock:
            _state["val"] = val
    except Exception:
        pass
    finally:
        with _lock:
            _state["at"] = time.time()
            _state["running"] = False


def lookup(brands) -> dict:
    """Memory only, never blocks: {brand: info} for what is ready right now.
    Starts a background refresh when nothing has run in the last 30 minutes."""
    try:
        with _lock:
            stale = time.time() - _state["at"] >= REFRESH_SECONDS
            if stale and not _state["running"]:
                _state["running"] = True
                threading.Thread(target=_worker, name="brand-weekday", daemon=True).start()
            val = _state["val"]
        if not val:
            return {}
        return {b: val[b] for b in (brands or []) if b in val}
    except Exception:
        return {}
