import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import fb_region_payoff as F

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def iso(days):
    return (NOW - timedelta(days=days)).isoformat()


conn = sqlite3.connect(":memory:")  # never the real database
conn.execute("CREATE TABLE seen (global_id TEXT, url TEXT, title TEXT, source_name TEXT, price TEXT, "
             "first_seen TEXT, last_seen TEXT, posted_at TEXT, confirmed_live_at TEXT, starred_at TEXT, "
             "hidden INTEGER DEFAULT 0, duplicate INTEGER DEFAULT 0)")
conn.execute("CREATE TABLE ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")


def add(i, src, price, days=1, starred=None, hidden=0, dup=0):
    conn.execute("INSERT INTO seen VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                 ("g%d" % i, "https://fb/%d" % i, "Neve 1073 preamp", src, price, iso(days), iso(days), iso(days),
                  iso(days), starred, hidden, dup))


# Texas: 35 ads, none starred or opened -> flagged lowest priority
for i in range(35):
    add(i, "FB Marketplace — Texas", "$1,000")
# Midwest: 3 ads, one starred, one opened, one hidden
add(100, "FB Marketplace — Midwest", "$800", starred=iso(1))
add(101, "FB Marketplace — Midwest", "$300", hidden=1)
add(102, "FB Marketplace — Midwest", "$900")
conn.execute("INSERT INTO ad_opens VALUES ('g102', 1, ?)", (iso(0),))
# Not counted: old ad, duplicate, other site
add(200, "FB Marketplace — Midwest", "$900", days=60)
add(201, "FB Marketplace — Midwest", "$900", dup=1)
add(202, "Craigslist - Seattle", "$900")
conn.commit()

rows = F.region_payoff(conn, now=NOW)
by = {r["region"]: r for r in rows}
assert set(by) == {"Texas", "Midwest"}, by
t, m = by["Texas"], by["Midwest"]
assert t["ads"] == 35 and t["starred"] == 0 and t["opened"] == 0 and t["hidden"] == 0, t
assert t["note"] == "no star or open in 30 days: lowest priority" and t["flag"] is True, t
assert t["fresh"] == 35, t
assert m["ads"] == 3 and m["starred"] == 1 and m["opened"] == 1 and m["hidden"] == 1, m
assert m["fresh"] == 2, m  # the $300 one is out of budget
assert m["note"] == "too few ads to judge" and m["flag"] is False, m
assert rows[0]["region"] == "Texas"  # busiest first
assert F.region_of("Craigslist - Seattle") is None and F.region_of(None) is None
assert F.region_of("FB Marketplace — The South") == "The South"

# Never raises
assert F.region_payoff(sqlite3.connect(":memory:"), now=NOW) == []
assert F.region_payoff("junk") == []

# Health page renders the table
import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/health", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200, r.status_code
body = r.get_data(as_text=True)
assert "Facebook regions" in body and 'id="fb-region-payoff"' in body
print("table on page: True")
print("OK")
