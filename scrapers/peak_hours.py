"""Peak hours for the saved-searches job.

Looks at the hour of day (Los Angeles time) when the listings you starred were
first seen. Those are the hours fresh gear you like actually shows up. In those
hours the 15-minute job runs every time; in the quiet hours it runs every other
time (so the total load is lower, never higher). With fewer than 20 starred
items there is not enough data, so every tick runs exactly as before.
"""
import sqlite3
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Los_Angeles")
MIN_STARRED = 20
CACHE_SECONDS = 3600
DEFAULT_DB = "/data/seen_listings.db"

_cache = {"at": 0.0, "db": None, "hours": None}
_skipped_last = False


def _to_local_hour(text):
    try:
        dt = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(TZ).hour


def _compute(db_path):
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=5)
        try:
            rows = conn.execute(
                "SELECT first_seen FROM seen WHERE favorite = 1 AND first_seen IS NOT NULL"
            ).fetchall()
        finally:
            conn.close()
    except Exception:
        return set()
    counts = [0] * 24
    total = 0
    for (fs,) in rows:
        h = _to_local_hour(fs)
        if h is not None:
            counts[h] += 1
            total += 1
    if total < MIN_STARRED:
        return set()
    mean = total / 24.0
    return {h for h in range(24) if counts[h] >= mean}


def peak_hours(db_path=DEFAULT_DB):
    """Set of hours 0-23 (LA time) that are busy for starred listings.
    Empty set means not enough data. Cached for an hour."""
    now = time.time()
    if (_cache["hours"] is not None and _cache["db"] == db_path
            and now - _cache["at"] < CACHE_SECONDS):
        return _cache["hours"]
    hours = _compute(db_path)
    _cache.update(at=now, db=db_path, hours=hours)
    return hours


def should_run_tick(now=None, db_path=DEFAULT_DB):
    """True if this tick should run. Peak hours (or no data): always.
    Off-peak: every other tick."""
    global _skipped_last
    try:
        hours = peak_hours(db_path)
        if not hours:
            return True
        now = now or datetime.now(TZ)
        if now.tzinfo is None:
            now = now.replace(tzinfo=TZ)
        if now.astimezone(TZ).hour in hours:
            _skipped_last = False
            return True
        if _skipped_last:
            _skipped_last = False
            return True
        _skipped_last = True
        return False
    except Exception:
        return True
