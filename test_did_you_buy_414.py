import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import did_you_buy as D

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def iso(days):
    return (NOW - timedelta(days=days)).isoformat()


conn = sqlite3.connect(":memory:")  # never the real database
conn.execute("CREATE TABLE seen (global_id TEXT, url TEXT, title TEXT, source_name TEXT, price TEXT, "
             "sold INTEGER DEFAULT 0, pending INTEGER DEFAULT 0)")
conn.execute("CREATE TABLE ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")


def add(i, sold=0, pending=0, opened=1, days=1):
    conn.execute("INSERT INTO seen VALUES (?,?,?,?,?,?,?)",
                 ("g%d" % i, "https://x/%d" % i, "Neve 1073 #%d" % i, "Craigslist - Seattle", "$900", sold, pending))
    if opened:
        conn.execute("INSERT INTO ad_opens VALUES (?,1,?)", ("g%d" % i, iso(days)))


add(1, sold=1, days=1)
add(2, pending=1, days=2)
add(3)                       # still live: not listed
add(4, sold=1, opened=0)     # never opened: not listed
add(5, sold=1, days=60)      # opened too long ago
add(6, sold=1, days=3)       # already bought
for i in range(10, 25):
    add(i, sold=1, days=5)
conn.commit()

rows = D.did_you_buy(conn, bought_urls={"https://x/6"}, now=NOW)
urls = [r["url"] for r in rows]
assert len(rows) == 8, len(rows)
assert urls[0] == "https://x/1" and urls[1] == "https://x/2", urls
assert rows[1]["status"] == "pending" and rows[0]["status"] == "sold", rows[:2]
for bad in ("https://x/3", "https://x/4", "https://x/5", "https://x/6"):
    assert bad not in urls, bad
assert rows[0]["title"] and rows[0]["price"] == "$900" and rows[0]["source"]

assert D.did_you_buy(sqlite3.connect(":memory:"), bought_urls=set(), now=NOW) == []
assert D.did_you_buy("junk", bought_urls=set()) == []

import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/flips", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200, r.status_code
print("flips page 200")
print("OK")
