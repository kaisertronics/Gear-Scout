"""Synthetic-data test for scrapers/missed_ad_audit.py (build_next 322). No real DB writes."""
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import datetime, timedelta, timezone

from scrapers import missed_ad_audit as M

now = datetime.now(timezone.utc)


def iso(h_ago):
    return (now - timedelta(hours=h_ago)).isoformat()


# empty / nothing qualifies
r = M.summarize([])
assert not r["ok"] and r["total"] == 0 and "Nothing to report" in r["note"]
r = M.summarize([{"source_name": "A", "title": "t", "first_seen": iso(5), "starred_at": iso(1)}])
assert not r["ok"]
# bad data is skipped
assert not M.summarize([{"first_seen": "junk", "starred_at": "junk"}, {"first_seen": iso(30)}])["ok"]

rows = [
    {"source_name": "Slow", "title": "Neve 1073", "url": "u1", "first_seen": iso(100), "starred_at": iso(50)},  # 50h
    {"source_name": "Slow", "title": "API 512", "url": "u2", "first_seen": iso(100), "opened_at": iso(70)},     # 30h
    {"source_name": "Slow", "title": "SSL", "url": "u3", "first_seen": iso(100), "opened_at": iso(88)},         # 12h
    {"source_name": "Slow", "title": "Fresh", "url": "u4", "first_seen": iso(10), "opened_at": iso(5)},        # 5h: left out
    {"source_name": "Fast", "title": "Pre", "url": "u5", "first_seen": iso(40), "starred_at": iso(10)},        # 30h
]
r = M.summarize(rows)
assert r["ok"] and r["total"] == 4
assert [s["name"] for s in r["sources"]] == ["Slow", "Fast"] or r["sources"][0]["median_hours"] >= r["sources"][1]["median_hours"]
slow = [s for s in r["sources"] if s["name"] == "Slow"][0]
assert slow["count"] == 3 and abs(slow["median_hours"] - 30) < 0.2, slow
assert slow["examples"][0]["title"] == "Neve 1073"
assert len(M.summarize(rows, examples=1)["sources"][0]["examples"]) == 1

# find() against a throwaway database
d = tempfile.mkdtemp()
p = os.path.join(d, "t.db")
c = sqlite3.connect(p)
c.execute("CREATE TABLE seen (global_id TEXT PRIMARY KEY, source_name TEXT, title TEXT, url TEXT, first_seen TEXT, starred_at TEXT)")
c.execute("CREATE TABLE ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
c.execute("INSERT INTO seen VALUES ('a','Slow','Ad A','ua',?,?)", (iso(100), iso(40)))
c.execute("INSERT INTO seen VALUES ('b','Fast','Ad B','ub',?,NULL)", (iso(60),))
c.execute("INSERT INTO ad_opens VALUES ('b',1,?)", (iso(20),))
c.commit()
c.close()
f = M.find(db_path=p)
assert f["ok"] and f["total"] == 2, f
print("OK")
