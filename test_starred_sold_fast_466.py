"""Item 466 test: starred-ads-sold-fast line. Run inside the dashboard container."""
import sqlite3
import sys
import time

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import starred_sold_fast as S


def mk(rows):
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE seen (source_name TEXT, favorite INT, sold INT, starred_at TEXT, sold_at TEXT)")
    c.executemany("INSERT INTO seen VALUES (?,?,?,?,?)", rows)
    return c


# empty -> nothing
assert S.compute(mk([])) is None and S.line(mk([])) == ""
# slow sale, sale before star, unsold, not starred, missing dates -> nothing
c = mk([("Reverb - x", 1, 1, "2026-11-01T00:00:00+00:00", "2026-11-10T00:00:00+00:00"),
        ("Reverb - x", 1, 1, "2026-11-05T00:00:00+00:00", "2026-11-01T00:00:00+00:00"),
        ("Reverb - x", 1, 0, "2026-11-01T00:00:00+00:00", "2026-11-02T00:00:00+00:00"),
        ("Reverb - x", 0, 1, "2026-11-01T00:00:00+00:00", "2026-11-02T00:00:00+00:00"),
        ("Reverb - x", 1, 1, None, "2026-11-02T00:00:00+00:00")])
assert S.compute(c) is None
# one case
c = mk([("Craigslist - Boston", 1, 1, "2026-11-01T00:00:00+00:00", "2026-11-02T12:00:00+00:00")])
assert S.compute(c) == {"total": 1, "by_site": {"Craigslist": 1}}
assert "1 of your starred ads sold within 3 days of you starring it (Craigslist 1)" in S.line(c)
# several sites
c = mk([("FB Marketplace", 1, 1, "2026-11-01T00:00:00+00:00", "2026-11-03T00:00:00+00:00"),
        ("Facebook - Boston", 1, 1, "2026-11-01T00:00:00+00:00", "2026-11-04T00:00:00+00:00"),
        ("eBay", 1, 1, "2026-11-01T00:00:00+00:00", "2026-11-01T05:00:00+00:00"),
        ("eBay", 1, 1, "2026-11-01T00:00:00+00:00", "2026-11-04T00:00:01+00:00")])
d = S.compute(c)
assert d == {"total": 3, "by_site": {"Facebook": 2, "eBay": 1}}, d
assert S.line(c).startswith("3 of your starred ads sold within 3 days of you starring them (Facebook 2, eBay 1)")
# broken connection never raises
assert S.compute(None) is None and S.line(None) == ""
c2 = sqlite3.connect(":memory:")
assert S.compute(c2) is None
# page-time call never waits: cold cache returns "" at once (the read runs in the background)
S._kick = lambda: None
S._cache.update(ok=False, line="", at=0.0)
t0 = time.time()
assert S.cached_line() == "" and time.time() - t0 < 0.05
S._cache.update(ok=True, line="x", at=time.time())
assert S.cached_line() == "x"
print("ok")
