import os
import sqlite3
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import datetime, timedelta, timezone
from scrapers import lowest_price as lp

key = lambda t: "sm58" if t and "sm58" in t.lower() else None


def ad(price, low=None, current=True, title="Shure SM58 mic"):
    return {"title": title, "url": "u", "source": "x", "price": price, "low": low or price, "current": current}


# pure: current ad below all others -> flagged
r = lp.find_lowest([ad(60), ad(90, current=False), ad(100), ad(95)], {"sm58"}, key)
assert len(r) == 1 and r[0]["price"] == 60 and r[0]["prev_low"] == 90 and r[0]["saving_pct"] == 33, r
# not cheapest -> none
assert lp.find_lowest([ad(95), ad(90, current=False), ad(100), ad(95)], {"sm58"}, key) == []
# an old ad once sold cheaper (price history low) blocks it
assert lp.find_lowest([ad(60), ad(90, low=50, current=False), ad(100), ad(95)], {"sm58"}, key) == []
# too few ads, not starred, junk input
assert lp.find_lowest([ad(60), ad(90)], {"sm58"}, key) == []
assert lp.find_lowest([ad(60), ad(90), ad(91), ad(92)], {"other"}, key) == []
assert lp.find_lowest(None, {"sm58"}, key) == []
assert lp.find_lowest([{"title": None}, ad(1)], {"sm58"}, key) == []

# real-ish: temp in-memory db
c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE seen (global_id TEXT, source_name TEXT, title TEXT, first_seen TEXT, price TEXT,"
          " url TEXT, favorite INT, duplicate INT, sold INT, last_seen TEXT)")
c.execute("CREATE TABLE price_history (global_id TEXT, price TEXT, value REAL, at TEXT)")
now = datetime.now(timezone.utc)
iso = lambda d: (now - timedelta(days=d)).isoformat()
rows = [("a", 0, 1, 200, 10), ("b", 0, 0, 180, 20), ("c", 0, 0, 170, 40), ("d", 0, 0, 190, 60), ("e", 0, 0, 120, 0)]
for gid, _, fav, p, age in rows:
    c.execute("INSERT INTO seen VALUES (?,?,?,?,?,?,?,0,0,?)",
              (gid, "reverb", "Shure SM58 mic", iso(age), "$%d" % p, "http://x/" + gid, fav, iso(0 if gid == "e" else age)))
    c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$%d" % p, p, iso(age)))
res = lp.build_report(c, now=now)
print(res)
assert len(res) == 1 and res[0]["price"] == 120 and res[0]["prev_low"] == 170, res
print("OK")
