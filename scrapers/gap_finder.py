"""Quiet hours: hours in the last 7 days when a site found no new ads, even though it
usually finds some at that time of day (Los Angeles time).

Based on the first_seen time stored with each ad. One query limited to the last 7 days
(uses the first_seen index), done in the background by bg_cache, never while a page is
loading. Stored data only; reads the database, sends and changes nothing.
"""
import logging
import sqlite3
from datetime import datetime, timedelta, timezone

from scrapers.peak_hours import TZ

logger = logging.getLogger(__name__)

DAYS = 7
MIN_ADS = 40          # a site needs this many new ads in the week before "usually" means anything
USUAL_SHARE = 0.6     # an hour counts as "usual" if ads showed up in at least this share of the days...
USUAL_MIN_DAYS = 4    # ...and on at least this many days
TOP_SOURCES = 8
MAX_LISTED = 6
DEFAULT_DB = "/data/seen_listings.db"
_DAYNAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _hour_label(h):
    return "%d%s" % ((h % 12) or 12, "am" if h < 12 else "pm")


def _slot_label(dt):
    return "%s %s %d, %s" % (_DAYNAMES[dt.weekday()], dt.strftime("%b"), dt.day, _hour_label(dt.hour))


def _parse(text):
    try:
        dt = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _fetch(db_path, cutoff):
    conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=5)
    try:
        return conn.execute(
            "SELECT source_name, first_seen FROM seen WHERE first_seen >= ? LIMIT 200000", (cutoff,)).fetchall()
    finally:
        conn.close()


def compute(db_path=None, now=None):
    """[{source, total, quiet: [labels, newest first], more}] busiest sites first, only sites with
    at least one quiet hour. Empty list when nothing stands out."""
    db_path = db_path or DEFAULT_DB
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=DAYS)
    rows = _fetch(db_path, cutoff.isoformat())

    per_source = {}
    for name, fs in rows:
        dt = _parse(fs)
        if not name or dt is None:
            continue
        local = dt.astimezone(TZ)
        key = local.replace(minute=0, second=0, microsecond=0)
        d = per_source.setdefault(name, {})
        d[key] = d.get(key, 0) + 1

    # Whole hours that are completely inside the 7-day window and already over.
    first = cutoff.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    last = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)
    slots = []
    t = first
    while t <= last:
        slots.append(t.astimezone(TZ).replace(minute=0, second=0, microsecond=0))
        t += timedelta(hours=1)

    out = []
    busiest = sorted(per_source.items(), key=lambda kv: -sum(kv[1].values()))[:TOP_SOURCES]
    for name, counts in busiest:
        total = sum(counts.values())
        if total < MIN_ADS:
            continue
        by_hour = {}
        for s in slots:
            by_hour.setdefault(s.hour, []).append(s)
        quiet = []
        for h, hs in by_hour.items():
            active = sum(1 for s in hs if counts.get(s))
            if active >= USUAL_MIN_DAYS and active >= USUAL_SHARE * len(hs):
                quiet.extend(s for s in hs if not counts.get(s))
        if not quiet:
            continue
        quiet.sort(reverse=True)
        out.append({"source": name, "total": total, "count": len(quiet),
                    "quiet": [_slot_label(s) for s in quiet[:MAX_LISTED]],
                    "more": max(0, len(quiet) - MAX_LISTED)})
    out.sort(key=lambda x: -x["total"])
    return out
