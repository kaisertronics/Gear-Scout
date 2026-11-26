import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import push_open_rate as P


def mk():
    d = tempfile.mkdtemp()
    c = sqlite3.connect(os.path.join(d, "t.db"))
    c.execute("""CREATE TABLE push_log (id INTEGER PRIMARY KEY AUTOINCREMENT,
        sent_at TEXT, type TEXT, title TEXT, opened_at TEXT, link TEXT)""")
    return c


def add(c, typ, title, opened):
    c.execute("INSERT INTO push_log (sent_at,type,title,opened_at) VALUES ('x',?,?,?)",
              (typ, title, "t" if opened else None))


# empty table
c = mk()
assert P.open_rates(50, conn=c) == []

# mixed kinds
add(c, "Price drop", "Price cut: Neve", True)
add(c, "Wanted", "New: API 500", False)
add(c, "Star nudge", "Still thinking about this?", True)
add(c, "Other", "Daily digest ready", False)
add(c, "System", "Test push", True)
rows = {r["kind"]: r for r in P.open_rates(50, conn=c)}
assert rows["Deal"] == {"kind": "Deal", "sent": 2, "opened": 1, "percent": 50}, rows
assert rows["Star nudge"]["percent"] == 100
assert rows["Digest"]["sent"] == 1 and rows["Digest"]["percent"] == 0
assert len(rows) == 3  # system push not counted

# only last 50 count
c = mk()
for i in range(60):
    add(c, "Wanted", "New: x", i >= 50)  # oldest 50 unopened, newest 10 opened
r = P.open_rates(50, conn=c)
assert r[0]["sent"] == 50 and r[0]["opened"] == 10 and r[0]["percent"] == 20, r

# never raises
class Bad:
    def execute(self, *a, **k):
        raise RuntimeError("boom")
assert P.open_rates(50, conn=Bad()) == []
c2 = sqlite3.connect(":memory:")  # no table
assert P.open_rates(50, conn=c2) == []
print("ok")
