import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import owner_habits_line as H

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)


def iso(days):
    return (NOW - timedelta(days=days)).isoformat()


def make(path, stars=(), opens=(), hides=(), tables=True):
    c = sqlite3.connect(path)
    if tables:
        c.execute("CREATE TABLE seen (global_id TEXT, favorite INTEGER, starred_at TEXT)")
        c.execute("CREATE TABLE ad_opens (global_id TEXT, opens INTEGER, last_open TEXT)")
        c.execute("CREATE TABLE hide_reasons (global_id TEXT, created TEXT)")
    for i, d in enumerate(stars):
        c.execute("INSERT INTO seen VALUES (?,1,?)", ("s%d" % i, iso(d)))
    c.execute("INSERT INTO seen VALUES ('x',0,?)", (iso(1),)) if tables else None  # not a favorite
    for i, d in enumerate(opens):
        c.execute("INSERT INTO ad_opens VALUES (?,1,?)", ("o%d" % i, iso(d)))
    for i, d in enumerate(hides):
        c.execute("INSERT INTO hide_reasons VALUES (?,?)", ("h%d" % i, (NOW - timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%S")))
    c.commit()
    c.close()


d = tempfile.mkdtemp()
p = os.path.join(d, "a.db")
make(p, stars=[1, 2, 30], opens=[0.5, 3, 9], hides=[1, 2, 3, 20])
got = H.line(p, NOW)
assert got == "Last 7 days: you starred 2 ads, opened 2 and hid 3.", got

p2 = os.path.join(d, "b.db")
make(p2, stars=[1], opens=[], hides=[])
assert H.line(p2, NOW) == "Last 7 days: you starred 1 ad, opened 0 and hid 0.", H.line(p2, NOW)

p3 = os.path.join(d, "c.db")
make(p3, stars=[40], opens=[40], hides=[40])
assert H.line(p3, NOW) == "", "nothing recent -> empty"

p4 = os.path.join(d, "d.db")  # no tables at all
make(p4, tables=False)
assert H.line(p4, NOW) == ""

assert H.line(os.path.join(d, "missing.db"), NOW) == ""  # read-only open of a missing file: no error, no file made
assert not os.path.exists(os.path.join(d, "missing.db"))

p5 = os.path.join(d, "e.db")  # only hides table exists
c = sqlite3.connect(p5)
c.execute("CREATE TABLE hide_reasons (global_id TEXT, created TEXT)")
c.execute("INSERT INTO hide_reasons VALUES ('a', ?)", (iso(1),))
c.commit()
c.close()
assert H.line(p5, NOW) == "Last 7 days: you hid 1 ad.", H.line(p5, NOW)
print("ok")
