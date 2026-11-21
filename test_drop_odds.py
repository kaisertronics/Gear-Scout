import sqlite3
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, ".")
from scrapers import drop_odds

now = datetime.now(timezone.utc)
iso = lambda d: d.isoformat()

c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE seen (global_id TEXT, source_name TEXT, title TEXT, first_seen TEXT)")
c.execute("CREATE TABLE price_history (global_id TEXT, price TEXT, value REAL, at TEXT)")

T = "Universal Audio 1176LN compressor"
# 6 Reverb ads: 2 dropped within 7 days, 1 dropped after 20 days, 3 never dropped
for i in range(6):
    gid = f"r{i}"
    first = now - timedelta(days=60)
    c.execute("INSERT INTO seen VALUES (?,?,?,?)", (gid, "Reverb", T, iso(first)))
    c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$1000", 1000.0, iso(first)))
    if i < 2:
        c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$900", 900.0, iso(first + timedelta(days=3))))
    elif i == 2:
        c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$900", 900.0, iso(first + timedelta(days=20))))
# Only 3 eBay ads of the same model: too few
for i in range(3):
    gid = f"e{i}"
    c.execute("INSERT INTO seen VALUES (?,?,?,?)", (gid, "eBay", T, iso(now)))
    c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$1000", 1000.0, iso(now)))

listings = [
    {"global_id": "r0", "source_name": "Reverb", "title": T},
    {"global_id": "e0", "source_name": "eBay", "title": T},
    {"global_id": "x", "source_name": "Reverb", "title": "zzz unknown thing"},
]
out = drop_odds.lines_for(listings, c)
print(out)
assert "r0" in out and "33%" in out["r0"] and "based on 6 ads" in out["r0"] and "Reverb" in out["r0"], out
assert "e0" not in out and "x" not in out
assert drop_odds.lines_for([], c) == {}
print("OK")
