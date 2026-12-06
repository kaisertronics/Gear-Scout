"""Plain script: python3 tests/test_stolen_photo_514.py"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import stolen_photo as sp

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE seen (global_id TEXT, url TEXT, image_url TEXT, seller TEXT, first_seen TEXT)")
rows = [
    ("a", "u/a", "http://x/p1.jpg?w=1", "Bob", "2026-01-01"),
    ("b", "u/b", "http://x/p1.jpg?w=9", "Eve", "2026-02-01"),   # newer, different seller
    ("c", "u/c", "http://x/p2.jpg", "Bob", "2026-01-01"),
    ("d", "u/d", "http://x/p2.jpg", "bob ", "2026-02-01"),      # same seller
    ("e", "u/e", "", "Z", "2026-01-01"),
    ("f", "u/f", "", "Y", "2026-01-02"),                          # blank
    ("g", "u/g", "http://x/no-image.png", "Z", "2026-01-01"),
    ("h", "u/h", "http://x/no-image.png", "Y", "2026-01-02"),    # placeholder
    ("i", "u/i", "http://x/p3.jpg", "Q", "2026-03-01"),          # seller unknown on one side
    ("j", "u/j", "http://x/p3.jpg", None, "2026-03-02"),
]
for n in range(7):
    rows.append(("s%d" % n, "u/s%d" % n, "http://x/stock.jpg", "S%d" % n, "2026-01-0%d" % (n + 1)))
conn.executemany("INSERT INTO seen VALUES (?,?,?,?,?)", rows)
m = sp.build_map(conn)

assert "http://x/stock.jpg" not in m          # shared by >5 ads
assert "http://x/no-image.png" not in m       # placeholder
assert "http://x/p1.jpg" in m

def L(gid, img, seller, first):
    return {"global_id": gid, "image_url": img, "seller": seller, "first_seen": first}

assert sp.tag(L("b", "http://x/p1.jpg?w=9", "Eve", "2026-02-01"), m) == sp.LABEL
assert sp.tag(L("a", "http://x/p1.jpg?w=1", "Bob", "2026-01-01"), m) is None   # oldest: no flag
assert sp.tag(L("d", "http://x/p2.jpg", "bob", "2026-02-01"), m) is None       # same seller
assert sp.tag(L("f", "", "Y", "2026-01-02"), m) is None                         # blank
assert sp.tag(L("h", "http://x/no-image.png", "Y", "2026-01-02"), m) is None
assert sp.tag(L("j", "http://x/p3.jpg", None, "2026-03-02"), m) is None         # unknown seller
assert sp.tag(L("s6", "http://x/stock.jpg", "S6", "2026-01-07"), m) is None
assert sp.tag(L("zz", "http://x/p1.jpg", "Eve", "2026-02-01"), m) == sp.LABEL   # not in table by id
assert sp.tag(None, m) is None and sp.tag({}, m) is None and sp.tag("x", m) is None
# same ad id never matches itself
assert sp.tag(L("a", "http://x/p1.jpg", "Eve", "2026-05-01"), {"http://x/p1.jpg": [("2026-05-01", "bob", "a"), ("2026-06-01", "x", "q")]}) is None
print("ok")
