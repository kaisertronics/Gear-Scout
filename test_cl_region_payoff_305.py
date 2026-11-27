import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import cl_region_payoff as P

NOW = datetime.now(timezone.utc)


def iso(days_ago):
    return (NOW - timedelta(days=days_ago)).isoformat()


def mk(with_opens=True):
    d = tempfile.mkdtemp()
    c = sqlite3.connect(os.path.join(d, "t.db"))
    c.execute("""CREATE TABLE seen (global_id TEXT PRIMARY KEY, source_name TEXT, title TEXT, first_seen TEXT,
        url TEXT, price TEXT, posted_at TEXT, last_seen TEXT, confirmed_live_at TEXT, starred_at TEXT,
        duplicate INTEGER DEFAULT 0, live_only INTEGER DEFAULT 0, seller TEXT, location TEXT)""")
    if with_opens:
        c.execute("CREATE TABLE ad_opens (global_id TEXT PRIMARY KEY, opens INTEGER, last_open TEXT)")
    return c


def add(c, gid, sub, price, first=1, star=None, opened=None):
    c.execute("INSERT INTO seen (global_id, source_name, title, first_seen, url, price, starred_at) VALUES (?,?,?,?,?,?,?)",
              (gid, "Craigslist — x", "Neve 1073 " + gid, iso(first), f"https://{sub}.craigslist.org/view/d/{gid}", price,
               iso(star) if star is not None else None))
    if opened is not None:
        c.execute("INSERT INTO ad_opens VALUES (?,?,?)", (gid, 1, iso(opened)))


# region_of
assert P.region_of("https://seattle.craigslist.org/x") == "US West"
assert P.region_of("https://newyork.craigslist.org/x") == "US East"
assert P.region_of("https://boise.craigslist.org/x") == P.OTHER_AREA
assert P.region_of("https://www.craigslist.org/view/d/x") == P.UNKNOWN
assert P.region_of(None) == P.UNKNOWN

# counts
c = mk()
add(c, "a1", "seattle", "$1,000", star=2, opened=1)       # West: ad, star, open, fresh
add(c, "a2", "seattle", "$100")                            # West: ad only, out of budget
add(c, "a3", "chicago", "$900", first=2)                   # Central: fresh in budget only
add(c, "a4", "newyork", "$900", first=2)                   # East: ad, nothing else...
c.execute("UPDATE seen SET first_seen=? WHERE global_id='a4'", (iso(40),))  # too old -> not counted at all
add(c, "a5", "www", "$800", opened=3)                      # unknown: fresh + opened
rows = {r["region"]: r for r in P.region_payoff(conn=c, now=NOW)}
w = rows["US West"]
assert (w["ads"], w["starred"], w["opened"], w["fresh"]) == (2, 1, 1, 1), w
ce = rows["US Central"]
assert (ce["ads"], ce["starred"], ce["opened"], ce["fresh"]) == (1, 0, 0, 1), ce
assert not ce["flag"]
e = rows["US East"]
assert (e["ads"], e["starred"], e["opened"], e["fresh"]) == (0, 0, 0, 0), e
assert not e["flag"] and "can't tell" in e["note"], e  # no ads of its own: don't blame it
u = rows[P.UNKNOWN]
assert u["opened"] == 1 and u["fresh"] == 1 and not u["flag"], u
assert list(rows)[:3] == ["US West", "US Central", "US East"]

# zero payoff with ads of its own is flagged
c = mk()
add(c, "b1", "chicago", "$50")
add(c, "b2", "chicago", "$5000")
r = {x["region"]: x for x in P.region_payoff(conn=c, now=NOW)}
assert r["US Central"]["flag"] and "consider trimming" in r["US Central"]["note"], r["US Central"]

# a stale post is not "fresh": posted 10 days before it was found
c = mk()
add(c, "c1", "seattle", "$1,000")
c.execute("UPDATE seen SET posted_at=? WHERE global_id='c1'", (iso(11),))
r = {x["region"]: x for x in P.region_payoff(conn=c, now=NOW)}
assert r["US West"]["fresh"] == 0 and r["US West"]["flag"], r["US West"]

# works without the opens table
c = mk(with_opens=False)
add(c, "d1", "seattle", "$700", star=1)
r = {x["region"]: x for x in P.region_payoff(conn=c, now=NOW)}
assert r["US West"]["starred"] == 1 and r["US West"]["opened"] == 0

# missing columns / tables / errors never raise
c2 = sqlite3.connect(":memory:")
assert P.region_payoff(conn=c2) == []
c3 = sqlite3.connect(":memory:")
c3.execute("CREATE TABLE seen (global_id TEXT, url TEXT, first_seen TEXT)")
c3.execute("INSERT INTO seen VALUES ('z', 'https://seattle.craigslist.org/z', ?)", (iso(1),))
assert isinstance(P.region_payoff(conn=c3, now=NOW), list)


class Bad:
    def execute(self, *a, **k):
        raise RuntimeError("boom")
assert P.region_payoff(conn=Bad()) == []
print("ok")
