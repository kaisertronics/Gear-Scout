import sqlite3
from datetime import datetime, timedelta, timezone

from scrapers.hidden_regret import regret_list

now = datetime.now(timezone.utc)
ago = lambda d: (now - timedelta(days=d)).isoformat()

c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE seen (global_id TEXT, title TEXT, url TEXT, price TEXT, source_name TEXT, first_seen TEXT)")
c.execute("CREATE TABLE hidden_keys (key TEXT PRIMARY KEY, title TEXT, created TEXT)")
c.execute("CREATE TABLE price_history (global_id TEXT, price TEXT, value REAL, at TEXT)")


def ad(gid, hidden, prices):
    c.execute("INSERT INTO seen VALUES (?,?,?,?,?,?)", (gid, "Ad " + gid, "http://x/" + gid, "$1", "t", ago(20)))
    if hidden:
        c.execute("INSERT INTO hidden_keys VALUES (?,?,?)", ("gid:" + gid, "Ad " + gid, ago(10)))
    for d, v in prices:
        c.execute("INSERT INTO price_history VALUES (?,?,?,?)", (gid, "$%d" % v, v, ago(d)))


ad("drop40", True, [(15, 1000), (2, 600)])
ad("drop10", True, [(15, 1000), (2, 900)])
ad("nothidden", False, [(15, 1000), (2, 500)])
ad("oldhide", True, [(15, 1000), (2, 500)])
c.execute("UPDATE hidden_keys SET created = ? WHERE key = 'gid:oldhide'", (ago(60),))

res = regret_list(c)
print(res)
assert [r["title"] for r in res] == ["Ad drop40"], res
assert res[0]["old"] == 1000 and res[0]["new"] == 600 and res[0]["drop_pct"] == 40
assert c.execute("SELECT COUNT(*) FROM hidden_keys").fetchone()[0] == 3  # nothing written
print("OK")
