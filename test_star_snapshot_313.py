"""Item 313: star-time ad snapshot. Uses a temporary database, never /data."""
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import store, star_snapshot as S

tmp = Path(tempfile.mkdtemp()) / "t.db"
store.DB_PATH = tmp
store._schema_ready = False

with store._conn() as c:
    c.execute("INSERT INTO seen (global_id, source_name, title, first_seen, url, price, image_url, description, favorite) "
              "VALUES ('g1','Reverb','Neve 1073 clone','2026-11-01','http://x/1','900','http://p/1.jpg|http://p/2.jpg','nice unit',0)")
    c.execute("INSERT INTO seen (global_id, source_name, title, first_seen, url, price, image_url, description, favorite) "
              "VALUES ('g2','eBay','Old star','2026-10-01','http://x/2','500','http://p/3.jpg','older',1)")
    c.commit()

# starring saves a copy
store.set_favorite("g1", True)
s = S.get_snapshot("http://x/1")
assert s and s["title"] == "Neve 1073 clone" and s["price"] == "900", s
assert s["source"] == "Reverb" and s["description"] == "nice unit", s
assert s["image_url"] == "http://p/1.jpg", s
assert s["starred_at"], s

# one row per url, first copy wins even if the ad changes later
with store._conn() as c:
    c.execute("UPDATE seen SET price='1200' WHERE global_id='g1'")
    c.commit()
store.set_favorite("g1", False)
store.set_favorite("g1", True)
with store._conn() as c:
    n = c.execute("SELECT COUNT(*) FROM star_snapshots WHERE url='http://x/1'").fetchone()[0]
assert n == 1, n
assert S.get_snapshot("http://x/1")["price"] == "900"

# lazy backfill picked up the already-starred ad
old = S.get_snapshot("http://x/2")
assert old and old["title"] == "Old star", old

# verdict fallback shape
L = S.get_snapshot_listing("g2")
assert L and L["url"] == "http://x/2" and L["source_name"] == "eBay", L
assert S.get_snapshot("http://nope") is None

# a broken snapshot can never break starring
orig = S.save_snapshot
S.save_snapshot = lambda *a, **k: 1 / 0
store.set_favorite("g1", False)
store.set_favorite("g1", True)
S.save_snapshot = orig
with store._conn() as c:
    assert c.execute("SELECT favorite FROM seen WHERE global_id='g1'").fetchone()[0] == 1

# bad input never raises
assert S.save_snapshot(sqlite3.connect(":memory:"), {"title": "no url"}) is False
assert S.save_snapshot(sqlite3.connect(":memory:"), None) is False

print("OK test_star_snapshot_313")
