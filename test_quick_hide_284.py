import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import quick_hide as q

now = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)


def ago(**kw):
    return (now - timedelta(**kw)).isoformat()


# bands
assert q.band_of("$499") == "Under $500"
assert q.band_of("$500") == "$500-1,000"
assert q.band_of("$1,250.00") == "$1,000-2,000"
assert q.band_of("$2,000") == "$2,000+"
assert q.band_of("") == "Price unknown"
assert q.band_of(None) == "Price unknown"

# missing tables: empty, no error
c0 = sqlite3.connect(":memory:")
r = q.quick_hides(c0, now)
assert r["total"] == 0 and r["brands"] == [] and r["pushes"] == 0, r

c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE push_log (id INTEGER PRIMARY KEY, sent_at TEXT, type TEXT, title TEXT, opened_at TEXT)")
c.execute("CREATE TABLE hidden_keys (key TEXT PRIMARY KEY, title TEXT, created TEXT)")
c.execute("CREATE TABLE seen (global_id TEXT, title TEXT, price TEXT)")

# no pushes at all: empty
assert q.quick_hides(c, now)["pushes"] == 0

A = "Neumann U87 Ai large diaphragm mic"
B = "Neve 1073 preamp clone rack unit"
C = "Shure SM7B dynamic microphone"
D = "Old guitar pedal bundle thing"
for i, (t, p) in enumerate([(A, "$2,400"), (B, "$900"), (C, "$300"), (D, "$50")]):
    c.execute("INSERT INTO seen VALUES (?,?,?)", (str(i), t, p))
# pushes: A 30 min before hide, B 3 hours before hide (too slow), C 10 min before, D none
c.execute("INSERT INTO push_log (sent_at, type, title) VALUES (?,?,?)", (ago(days=1, minutes=30), "Wanted", "New: " + A))
c.execute("INSERT INTO push_log (sent_at, type, title) VALUES (?,?,?)", (ago(days=2, hours=3), "Wanted", "New: " + B))
c.execute("INSERT INTO push_log (sent_at, type, title) VALUES (?,?,?)", (ago(days=3, minutes=10), "Wanted", "New: " + C))
c.execute("INSERT INTO push_log (sent_at, type, title) VALUES (?,?,?)", (ago(days=40), "Wanted", "New: " + D))
# hides (two keys for the same ad count once)
c.execute("INSERT INTO hidden_keys VALUES ('a1',?,?)", (A, ago(days=1)))
c.execute("INSERT INTO hidden_keys VALUES ('a2',?,?)", (A, ago(days=1)))
c.execute("INSERT INTO hidden_keys VALUES ('b1',?,?)", (B, ago(days=2)))
c.execute("INSERT INTO hidden_keys VALUES ('c1',?,?)", (C, ago(days=3)))
c.execute("INSERT INTO hidden_keys VALUES ('d1',?,?)", (D, ago(days=40)))
c.commit()

r = q.quick_hides(c, now)
assert r["pushes"] == 3, r
assert r["total"] == 2, r
assert {b["band"]: b["count"] for b in r["bands"]} == {"$2,000+": 1, "Under $500": 1}, r["bands"]
assert sum(b["count"] for b in r["brands"]) == 2

# a closed table-less db still fails soft
c.execute("DROP TABLE hidden_keys")
assert q.quick_hides(c, now)["total"] == 0
print("quick hide 284 OK")
