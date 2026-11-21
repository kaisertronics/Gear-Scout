import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, ".")
from scrapers import drop_odds

now = datetime.now(timezone.utc)
iso = lambda d: d.isoformat()

c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE seen (global_id TEXT, source_name TEXT, title TEXT, first_seen TEXT)")
c.execute("CREATE TABLE price_history (global_id TEXT, price TEXT, value REAL, at TEXT)")

T = "Universal Audio 1176LN compressor"
for i in range(6):
    gid = f"r{i}"
    first = now - timedelta(days=60)
    c.execute("INSERT INTO seen VALUES (?,?,?,?)", (gid, "Reverb", T, iso(first)))
    c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$1000", 1000.0, iso(first)))
    if i < 2:
        c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$900", 900.0, iso(first + timedelta(days=3))))
    elif i == 2:
        c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$900", 900.0, iso(first + timedelta(days=20))))
for i in range(3):
    gid = f"e{i}"
    c.execute("INSERT INTO seen VALUES (?,?,?,?)", (gid, "eBay", T, iso(now)))
    c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$1000", 1000.0, iso(now)))

listings = [
    {"global_id": "r0", "source_name": "Reverb", "title": T},
    {"global_id": "e0", "source_name": "eBay", "title": T},
    {"global_id": "x", "source_name": "Reverb", "title": "zzz unknown thing"},
]

# 1. The scan itself (background-only code) gives the right numbers.
rates = drop_odds.compute_rates(c)
print(rates)

# 2. Page-load path with the cache NOT ready: shows nothing, never scans the DB.
scans = []
drop_odds.compute_rates = lambda *a, **k: scans.append(1) or rates
drop_odds._open_ro = lambda: (_ for _ in ()).throw(AssertionError("page load opened the DB"))
drop_odds._next_try = float("inf")  # keep kick() from starting a build
assert drop_odds.lines_for(listings) == {}
assert not scans

# 3. Cache ready: lookups only, no scan, no DB, fast.
drop_odds._rates, drop_odds._ready = rates, True
t0 = time.time()
for _ in range(200):
    out = drop_odds.lines_for(listings)
dt = time.time() - t0
assert not scans, "page load scanned"
assert "r0" in out and "33%" in out["r0"] and "based on 6 ads" in out["r0"] and "Reverb" in out["r0"], out
assert "e0" not in out and "x" not in out
assert drop_odds.lines_for([]) == {}
print("200 lookups: %.3fs" % dt)

# 4. kick() runs a build in the background and returns at once; not again within 6 hours.
drop_odds._ready, drop_odds._rates, drop_odds._next_try = False, {}, 0.0
t0 = time.time()
drop_odds.kick()
assert time.time() - t0 < 0.5
for _ in range(50):
    if drop_odds._ready:
        break
    time.sleep(0.1)
assert drop_odds._ready and len(scans) == 1, scans
drop_odds.kick()
drop_odds.kick()
time.sleep(0.3)
assert len(scans) == 1, "rebuilt too soon"
print("OK")
