"""Fresh-ad arrival times by site: when (weekday and hour, Los Angeles time) new
ads first showed up from each site over the last couple of weeks.

Based on the first_seen time only. freshness.py has no simple per-listing check
for past arrivals (it asks whether an ad is still live right now), so it is not
used here. Hidden, duplicate and live-only rows are left out. Stored data only;
reads the database and sends or changes nothing.
"""
import logging
import sqlite3
from datetime import datetime, timedelta, timezone

from scrapers.peak_hours import TZ, _to_local_hour
from scrapers.store import _conn

logger = logging.getLogger(__name__)

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
TOP_SOURCES = 6


def _hour_label(h):
    return "%d%s" % ((h % 12) or 12, "am" if h < 12 else "pm")


def _local_slot(text):
    """-> (weekday 0=Mon, hour) in LA time, or None."""
    hour = _to_local_hour(text)
    if hour is None:
        return None
    dt = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(TZ).weekday(), hour


def _rows(conn, cutoff):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(seen)").fetchall()}
    q = "SELECT source_name, first_seen FROM seen WHERE first_seen >= ? AND first_seen IS NOT NULL"
    for c in ("live_only", "hidden", "duplicate"):
        if c in cols:
            q += " AND %s = 0" % c
    return conn.execute(q, (cutoff,)).fetchall()


def report(db_path=None, days=14):
    """[{source, total, peak_label, grid}] for the top sources, busiest first.
    grid is 7 rows (Mon..Sun) of 24 hourly counts."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    if db_path:
        conn = sqlite3.connect("file:%s?mode=ro" % db_path, uri=True, timeout=5)
        try:
            rows = _rows(conn, cutoff)
        finally:
            conn.close()
    else:
        with _conn() as conn:
            rows = _rows(conn, cutoff)
    grids = {}
    for name, fs in rows:
        slot = _local_slot(fs)
        if not name or slot is None:
            continue
        g = grids.setdefault(name, [[0] * 24 for _ in range(7)])
        g[slot[0]][slot[1]] += 1
    out = []
    for name, g in grids.items():
        total = sum(sum(r) for r in g)
        best = max(((g[d][h], -d, -h) for d in range(7) for h in range(24)))
        d, h = -best[1], -best[2]
        out.append({"source": name, "total": total,
                    "peak_label": "%s %s" % (DAYS[d], _hour_label(h)), "grid": g})
    out.sort(key=lambda x: -x["total"])
    return out[:TOP_SOURCES]
