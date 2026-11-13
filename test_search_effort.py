"""Search effort report: ranks terms, flags 50+ hits with no stars, reads a temp DB, changes nothing."""
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import search_effort as se


def rows(n, term, stars=0, hides=0):
    out = []
    for i in range(n):
        out.append({"title": f"{term} {i}", "favorite": 1 if i < stars else 0,
                    "hidden": 1 if stars <= i < stars + hides else 0})
    return out


def match(r):
    return [(r["title"].split()[0])]


data = rows(60, "neve") + rows(60, "api", stars=2) + rows(10, "ssl", hides=4) + rows(5, "bad")
out = se.build(data, lambda r: [] if r["title"].startswith("bad") else match(r))
by = {e["term"]: e for e in out}
assert [e["term"] for e in out] == ["neve", "api", "ssl"], out
assert by["neve"]["note"] == se.FLAG_NOTE and by["neve"]["stars"] == 0
assert by["api"]["note"] == "" and by["api"]["stars"] == 2
assert by["ssl"]["hides"] == 4 and by["ssl"]["note"] == ""
assert len(se.build(rows(1, "a") + rows(1, "b"), match, limit=1)) == 1
assert se.build(None, match) == []
assert se.build([{"title": "x"}], lambda r: 1 / 0) == []

# build_report reads a temp sqlite DB read-only and leaves it unchanged
from scrapers import store, wanted
tmp = tempfile.mkdtemp()
path = os.path.join(tmp, "seen.db")
conn = sqlite3.connect(path)
conn.execute("CREATE TABLE seen (url TEXT, title TEXT, price TEXT, source_name TEXT, favorite INTEGER, hidden INTEGER, duplicate INTEGER, first_seen TEXT)")
from datetime import datetime, timezone
now = datetime.now(timezone.utc).isoformat()
for i in range(3):
    conn.execute("INSERT INTO seen VALUES (?,?,?,?,?,?,0,?)", (f"u{i}", "Neve 1073 preamp", "$900", "x", 1 if i == 0 else 0, 1 if i == 1 else 0, now))
conn.commit()
before = conn.execute("SELECT COUNT(*), SUM(favorite), SUM(hidden) FROM seen").fetchone()
conn.close()
store.DB_PATH = path
wanted.matchers = lambda cfg: [("neve 1073", lambda t: "neve 1073" in t.lower(), None, True)]
wanted.match = lambda title, price, ms, source=None: [m[0] for m in ms if m[1](title or "")]
res = se.build_report({})
assert res and res[0]["term"] == "neve 1073" and (res[0]["hits"], res[0]["stars"], res[0]["hides"]) == (3, 1, 1), res
conn = sqlite3.connect(path)
assert conn.execute("SELECT COUNT(*), SUM(favorite), SUM(hidden) FROM seen").fetchone() == before
print("ok")
