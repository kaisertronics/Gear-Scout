import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import arrival_heatmap

# Find a recent Tuesday 7pm Los Angeles time.
now = datetime.now(timezone.utc)
d = now - timedelta(days=1)
while True:
    loc = d.astimezone(arrival_heatmap.TZ)
    if loc.weekday() == 1:
        break
    d -= timedelta(days=1)
tue7 = loc.replace(hour=19, minute=30, second=0, microsecond=0).astimezone(timezone.utc)

path = os.path.join(tempfile.mkdtemp(), "t.db")
c = sqlite3.connect(path)
c.execute("CREATE TABLE seen (source_name TEXT, first_seen TEXT, live_only INTEGER DEFAULT 0, "
          "hidden INTEGER DEFAULT 0, duplicate INTEGER DEFAULT 0)")
rows = [("craigslist", tue7.isoformat(), 0, 0, 0),
        ("craigslist", (tue7 + timedelta(minutes=5)).isoformat(), 0, 0, 0),
        ("craigslist", (tue7 + timedelta(hours=1)).isoformat(), 0, 0, 0),
        ("craigslist", tue7.isoformat(), 0, 1, 0),   # hidden
        ("craigslist", tue7.isoformat(), 0, 0, 1),   # duplicate
        ("craigslist", tue7.isoformat(), 1, 0, 0),   # live only
        ("craigslist", (tue7 - timedelta(days=40)).isoformat(), 0, 0, 0),  # too old
        ("reverb", tue7.isoformat(), 0, 0, 0)]
c.executemany("INSERT INTO seen VALUES (?,?,?,?,?)", rows)
c.commit()
c.close()

rep = arrival_heatmap.report(path, days=14)
assert [r["source"] for r in rep] == ["craigslist", "reverb"], rep
cl = rep[0]
assert cl["total"] == 3, cl["total"]
assert cl["grid"][1][19] == 2 and cl["grid"][1][20] == 1, cl["grid"][1]
assert len(cl["grid"]) == 7 and all(len(r) == 24 for r in cl["grid"])
assert cl["peak_label"] == "Tue 7pm", cl["peak_label"]
assert rep[1]["total"] == 1
print("OK")
