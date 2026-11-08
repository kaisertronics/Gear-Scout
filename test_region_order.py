import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.region_order import region_star_counts, reorder_regions

d = tempfile.mkdtemp()
db = os.path.join(d, "t.db")
c = sqlite3.connect(db)
c.execute("CREATE TABLE seen (source_name TEXT, favorite INTEGER)")
rows = [("FB Marketplace A", 1)] * 1 + [("FB Marketplace B", 1)] * 3 + \
       [("FB Marketplace C", 0)] * 5 + [("Reverb", 1)] * 9
c.executemany("INSERT INTO seen VALUES (?,?)", rows)
c.commit()
c.close()

stars = region_star_counts(db)
assert stars == {"FB Marketplace A": 1, "FB Marketplace B": 3}, stars

sources = [
    {"name": "FB Marketplace A", "type": "facebook_marketplace_region"},
    {"name": "FB Marketplace Other", "type": "facebook_marketplace"},
    {"name": "FB Marketplace C", "type": "facebook_marketplace_region"},
    {"name": "FB Marketplace B", "type": "facebook_marketplace_region"},
]
fb_idx = [0, 1, 2, 3]
out = reorder_regions(fb_idx, sources, stars)
assert out == [3, 1, 0, 2], out
assert sorted(out) == sorted(fb_idx) and len(out) == len(fb_idx)
assert reorder_regions(fb_idx, sources, {}) == fb_idx
print("OK")
