"""Fresh-ad gap finder: hours of the day (Los Angeles time) when a site added no
new ads over the last 7 days although it usually does.

Stored data only: first_seen times and source_runs. Sends nothing, opens no sites.
find_gaps() is a pure function; report() reads the database and caches 30 minutes.
"""
import logging
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

from scrapers.peak_hours import TZ

logger = logging.getLogger(__name__)

DAYS = 7
MIN_ADS = 40           # a site needs this many new ads in the window to judge
MIN_RATE = 1.5         # "usually" = at least this many ads per active hour
MIN_RUN_DAYS = 4       # the hour must have been checked on this many of the 7 days
MIN_GAP_HOURS = 2      # a gap is at least this many hours in a row
MAX_LINES = 6
CACHE_SECONDS = 1800

_cache = {"at": 0.0, "val": None}
_lock = threading.Lock()


def _parse(text):
    try:
        dt = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _label(h):
    return "%d%s" % ((h % 12) or 12, "AM" if (h % 24) < 12 else "PM")


def _range_label(start, length):
    end = (start + length) % 24
    s, e = _label(start), _label(end)
    if s[-2:] == e[-2:]:
        return "%s-%s %s" % (s[:-2], e[:-2], s[-2:])
    return "%s-%s" % (s, e)


def _runs_of_hours(hours):
    """Group a set of hours (0-23) into runs of consecutive hours, wrapping midnight.
    -> list of (start, length)."""
    hs = set(hours)
    if not hs:
        return []
    if len(hs) == 24:
        return [(0, 24)]
    starts = [h for h in sorted(hs) if (h - 1) % 24 not in hs]
    out = []
    for s in starts:
        n = 0
        while (s + n) % 24 in hs:
            n += 1
        out.append((s, n))
    return out


def find_gaps(ads, runs, now=None, days=DAYS, tz=TZ):
    """ads: [(source, first_seen_iso)]; runs: [(source, ran_at_iso)] (successful runs).
    -> [{source, start, hours, label, rate, text}] worst first, at most MAX_LINES."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    ad_count = {}   # source -> [24 counts]
    run_days = {}   # source -> [set of dates per hour]
    for name, fs in ads:
        dt = _parse(fs)
        if not name or dt is None or dt < cutoff or dt > now:
            continue
        ad_count.setdefault(name, [0] * 24)[dt.astimezone(tz).hour] += 1
    for name, ra in runs:
        dt = _parse(ra)
        if not name or dt is None or dt < cutoff or dt > now:
            continue
        loc = dt.astimezone(tz)
        run_days.setdefault(name, [set() for _ in range(24)])[loc.hour].add(loc.date())
    out = []
    for name, counts in ad_count.items():
        total = sum(counts)
        rd = run_days.get(name)
        if total < MIN_ADS or not rd:
            continue
        checked = [len(rd[h]) >= MIN_RUN_DAYS for h in range(24)]
        gap_hours = [h for h in range(24) if checked[h] and counts[h] == 0]
        if not gap_hours:
            continue
        busy = [h for h in range(24) if counts[h] > 0]
        if len(busy) < 12:      # a few batch drops a day is not a "usually every hour" site
            continue
        seen_days = max(len(s) for s in rd) or 1
        rate = total / float(len(busy) * seen_days)
        if rate < MIN_RATE:
            continue
        for start, length in _runs_of_hours(gap_hours):
            if length < MIN_GAP_HOURS or length > 12:
                continue
            r = int(round(rate))
            out.append({
                "source": name, "start": start, "hours": length,
                "label": _range_label(start, length), "rate": r,
                "text": "%s: nothing new %s, usually %d ad%s/hour"
                        % (name, _range_label(start, length), r, "" if r == 1 else "s"),
            })
    out.sort(key=lambda g: (-g["hours"] * g["rate"], g["source"], g["start"]))
    return out[:MAX_LINES]


def _compute(db_path=None, days=DAYS):
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    if db_path:
        conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=5)
    else:
        from scrapers.store import _conn
        conn = _conn()
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)").fetchall()}
        q = "SELECT source_name, first_seen FROM seen WHERE first_seen >= ?"
        for c in ("live_only", "hidden", "duplicate"):
            if c in cols:
                q += " AND %s = 0" % c
        ads = conn.execute(q, (cutoff,)).fetchall()
        runs = conn.execute(
            "SELECT source_name, ran_at FROM source_runs WHERE ran_at >= ? AND success = 1",
            (cutoff,)).fetchall()
    finally:
        conn.close()
    return find_gaps(ads, runs, days=days)


def report(db_path=None):
    """Cached 30 minutes. Never raises; returns [] on any trouble."""
    with _lock:
        if _cache["val"] is not None and time.time() - _cache["at"] < CACHE_SECONDS:
            return _cache["val"]
    try:
        val = _compute(db_path)
    except Exception:
        logger.exception("fresh gap finder failed")
        val = []
    with _lock:
        _cache["val"], _cache["at"] = val, time.time()
    return val
