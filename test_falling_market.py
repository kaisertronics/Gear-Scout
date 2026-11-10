import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import falling_market

now = datetime.now(timezone.utc)
path = os.path.join(tempfile.mkdtemp(), "t.db")
c = sqlite3.connect(path)
c.execute("CREATE TABLE seen (title TEXT, price TEXT, first_seen TEXT, favorite INTEGER DEFAULT 0, duplicate INTEGER DEFAULT 0)")


def add(title, price, days, fav=0):
    c.execute("INSERT INTO seen VALUES (?,?,?,?,0)", (title, price, (now - timedelta(days=days)).isoformat(), fav))


# Falling starred model: 1000 -> 700
for i, p in enumerate((1000, 1010, 990)):
    add("Neumann U87 Ai microphone %d" % i, "$%d" % p, 60 + i, fav=1 if i == 0 else 0)
for i, p in enumerate((700, 710, 690)):
    add("Neumann U87 Ai microphone b%d" % i, "$%d" % (p + i), 3 + i)
# Steady starred model
for i in range(3):
    add("Shure SM7B microphone %d" % i, "$400", 70 + i, fav=1 if i == 0 else 0)
    add("Shure SM7B microphone n%d" % i, "$%d" % (405 + i), 2 + i)
# Falling but NOT starred
for i in range(3):
    add("Neve 1073 preamp old%d" % i, "$3000", 80 + i)
    add("Neve 1073 preamp new%d" % i, "$%d" % (1000 + 100 * i), 2 + i)
c.commit()
before = c.execute("SELECT COUNT(*) FROM seen").fetchone()[0]

res = falling_market.falling_models(c)
print(res)
assert len(res) == 1, res
assert "U87" in res[0]["model"] and res[0]["drop_pct"] >= 25
assert res[0]["old"] > res[0]["new"]
assert falling_market.falling_models(path) == res          # path works too
assert falling_market.falling_models(c, min_drop=50) == []  # threshold respected
assert c.execute("SELECT COUNT(*) FROM seen").fetchone()[0] == before  # no writes
c.execute("UPDATE seen SET favorite = 0")
assert falling_market.falling_models(c) == []               # nothing starred
print("OK")
