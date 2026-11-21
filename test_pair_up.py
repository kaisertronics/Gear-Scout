"""Self-contained test for scrapers/pair_up.py (temp in-memory SQLite, no site calls)."""
import os
import sqlite3
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import pair_up

NOW = datetime.now(timezone.utc)
ISO = NOW.isoformat()

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE seen (global_id TEXT, source_name TEXT, title TEXT, url TEXT, price TEXT, seller TEXT,"
             " location TEXT, first_seen TEXT, posted_at TEXT, last_seen TEXT, confirmed_live_at TEXT,"
             " sold INTEGER DEFAULT 0, pending INTEGER DEFAULT 0, hidden INTEGER DEFAULT 0,"
             " duplicate INTEGER DEFAULT 0, description TEXT, favorite INTEGER DEFAULT 0)")


def add(gid, title, price, seller, fav=0, sold=0, src="Craigslist — Austin"):
    conn.execute("INSERT INTO seen (global_id, source_name, title, url, price, seller, first_seen, posted_at,"
                 " last_seen, confirmed_live_at, sold, favorite) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                 (gid, src, title, "https://x.test/" + gid, price, seller, ISO, ISO, ISO, ISO, sold, fav))


add("star", "Genelec 8030A Studio Monitor", "$400", "alice", fav=1)
add("match", "Genelec 8030A Active Studio Monitor", "$450", "bob")
add("same", "Genelec 8030A Studio Monitor", "$300", "alice")          # same seller: must not match
add("other", "Genelec 8040A Studio Monitor", "$350", "carol")         # different model: must not match
add("pair", "Genelec 8030A Studio Monitors Pair", "$800", "dave")     # pair: must not match
add("sold", "Genelec 8030A Studio Monitor", "$200", "erin", sold=1)   # sold: must not match
conn.commit()

res = pair_up.compute(conn, now=NOW, relist_first={})
fails = []
if "star" not in res:
    fails.append("no match found for the starred 8030A")
else:
    if res["star"]["url"] != "https://x.test/match":
        fails.append("wrong match: %r" % res["star"]["url"])
    if res["star"]["price"] != 450:
        fails.append("wrong price: %r" % res["star"]["price"])
if len(res) != 1:
    fails.append("unexpected extra notes: %r" % list(res))

# Starred ad with only same-seller / different-model ads gets nothing.
conn.execute("UPDATE seen SET sold = 1 WHERE global_id = 'match'")
res2 = pair_up.compute(conn, now=NOW, relist_first={})
if res2:
    fails.append("same-seller / other-model / pair / sold ad matched: %r" % res2)

if fails:
    print("FAIL")
    for f in fails:
        print(" -", f)
    sys.exit(1)
print("OK: pair_up tests passed (match, same seller, different model, pair, sold)")
