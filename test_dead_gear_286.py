import os
import sqlite3
from datetime import datetime, timedelta, timezone
from scrapers import dead_gear

bad = 0


def check(name, ok):
    global bad
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        bad += 1


now = datetime.now(timezone.utc)
conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE seen (global_id TEXT, source_name TEXT, title TEXT, first_seen TEXT, price TEXT)")
rows = [
    ("1", "Reverb", "Shure VP88 UNTESTED, Parts Only", now - timedelta(days=1), "$100"),
    ("2", "eBay", "Neve 1073 for parts", now - timedelta(days=2), "$300"),
    ("3", "eBay", "LA-2A doesn't work", now - timedelta(days=3), "$900"),
    ("4", "Craigslist", "Neumann U87 mint", now - timedelta(days=1), "$2000"),
    ("5", "Reverb", "Broken Studer A80", now - timedelta(days=10), "$500"),
    ("6", "Reverb", "Tube mic needs tubes", now - timedelta(days=1), "$400"),
]
for gid, src, t, ts, p in rows:
    conn.execute("INSERT INTO seen VALUES (?,?,?,?,?)", (gid, src, t, ts.isoformat(), p))

r = dead_gear.dead_gear(conn, now=now)
check("counts 3 dead ads in last 7 days (old one excluded)", r["total"] == 3)
check("by source: eBay 2 first", r["sources"][0] == {"source": "eBay", "count": 2})
check("examples listed", len(r["examples"]) == 3 and r["examples"][0]["title"].startswith("Shure"))
check("normal ads not counted", not any("U87" in e["title"] for e in r["examples"]))

empty = sqlite3.connect(":memory:")
r2 = dead_gear.dead_gear(empty, now=now)
check("missing table -> empty, no raise", r2["total"] == 0 and r2["sources"] == [])

fixture = dead_gear.dead_gear(conn, now=now)
dead_gear.find = lambda: fixture  # wiring test: don't depend on the live DB being unlocked
import dashboard
c =dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
c.get("/health", headers={"X-GearScout-Test": "1"})  # first visit starts the background count
import time
for _ in range(20):  # other Health cards warm in the background too; wait for ours
    time.sleep(1.5)
    r = c.get("/health", headers={"X-GearScout-Test": "1"})
    if b"kept off Home this week" in r.data:
        break
print("/health", r.status_code)
check("Health renders 200", r.status_code == 200)
check("card text on Health", b"kept off Home this week" in r.data)

print("BAD:", bad, flush=True)
os._exit(1 if bad else 0)
