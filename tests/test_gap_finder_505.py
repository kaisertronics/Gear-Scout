"""Quiet hours (item 505): temp database, no live data."""
import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scrapers import gap_finder  # noqa: E402

NOW = datetime(2026, 12, 5, 20, 30, tzinfo=timezone.utc)


def _db(rows):
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE seen (url TEXT, source_name TEXT, first_seen TEXT)")
    conn.execute("CREATE INDEX seen_first_seen ON seen(first_seen)")
    conn.executemany("INSERT INTO seen VALUES (?,?,?)", rows)
    conn.commit()
    conn.close()
    return path


def _busy_source(name, skip_hour=None):
    """An ad every hour for 7 days; optionally nothing during the hour skip_hour (UTC)."""
    rows = []
    t = (NOW - timedelta(days=7)).replace(minute=10, second=0, microsecond=0)
    i = 0
    while t < NOW:
        if skip_hour is None or t != skip_hour:
            rows.append(("u%s%d" % (name, i), name, t.isoformat()))
            i += 1
        t += timedelta(hours=1)
    return rows


def test_finds_a_single_missing_hour():
    skip = (NOW - timedelta(days=2)).replace(hour=18, minute=10, second=0, microsecond=0)
    db = _db(_busy_source("eBay", skip_hour=skip))
    res = gap_finder.compute(db, now=NOW)
    assert len(res) == 1 and res[0]["source"] == "eBay"
    assert res[0]["count"] == 1 and len(res[0]["quiet"]) == 1
    local = skip.astimezone(gap_finder.TZ)
    assert gap_finder._hour_label(local.hour) in res[0]["quiet"][0]


def test_steady_site_has_no_gaps():
    db = _db(_busy_source("Reverb"))
    assert gap_finder.compute(db, now=NOW) == []


def test_small_site_ignored():
    rows = _busy_source("Tiny")[:10]
    assert gap_finder.compute(_db(rows), now=NOW) == []


def test_old_ads_and_empty_db_ignored():
    old = [("o%d" % i, "Old", (NOW - timedelta(days=30, hours=i)).isoformat()) for i in range(100)]
    assert gap_finder.compute(_db(old), now=NOW) == []
    assert gap_finder.compute(_db([]), now=NOW) == []


def test_never_usual_hour_not_reported():
    # Only active during 2 UTC hours each day: the other hours are never "usual", so not quiet hours.
    rows = []
    for d in range(7):
        for h in (17, 18):
            for k in range(4):
                t = (NOW - timedelta(days=d)).replace(hour=h, minute=5 + k, second=0, microsecond=0)
                if t < NOW:
                    rows.append(("x%d_%d_%d" % (d, h, k), "Craigslist", t.isoformat()))
    res = gap_finder.compute(_db(rows), now=NOW)
    hours_ok = {gap_finder._hour_label(h.astimezone(gap_finder.TZ).hour)
                for h in (NOW.replace(hour=17), NOW.replace(hour=18))}
    for r in res:
        for label in r["quiet"]:
            assert label.split(", ")[1] in hours_ok


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
