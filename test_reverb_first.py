"""Reverb-first morning digest test. Nothing is sent: _email_hits, load and
still_showing are replaced, and the listings DB is a throwaway in-memory one."""
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, ".")
import scrapers.store as store
import scrapers.mic_focus as mf

now = datetime.now(timezone.utc)


def ago(h):
    return (now - timedelta(hours=h)).isoformat()


db = sqlite3.connect(":memory:")
db.execute("""CREATE TABLE seen (url TEXT, title TEXT, price TEXT, source_name TEXT, description TEXT,
  first_seen TEXT, previous_price TEXT, price_dropped_at TEXT, hidden INT DEFAULT 0, duplicate INT DEFAULT 0,
  sold INT DEFAULT 0, pending INT DEFAULT 0)""")
ROWS = [
    # url, title, price, source, first_seen, prev, dropped_at, sold
    ("u/new", "Universal Audio 1176 LN", "$1,500", "Reverb", ago(5), None, None, 0),
    ("u/cut", "Neve 1073 preamp", "$1,200", "Reverb", ago(300), "$1,500", ago(8), 0),
    ("u/old", "Universal Audio LA-2A", "$2,000", "Reverb", ago(200), None, None, 0),
    ("u/sold", "Universal Audio 1176 Rev D", "$1,400", "Reverb", ago(3), None, None, 1),
    ("u/cl", "Universal Audio 1176 clone", "$300", "Craigslist", ago(2), None, None, 0),
    ("u/off", "Fender Strat", "$900", "Reverb", ago(2), None, None, 0),
    ("u/dupe", "Universal Audio 1176 other", "$1,100", "Reverb", ago(2), None, None, 0),
]
for u, t, p, s, fs, pp, pd, sold in ROWS:
    db.execute("INSERT INTO seen (url,title,price,source_name,description,first_seen,previous_price,price_dropped_at,sold)"
               " VALUES (?,?,?,?,?,?,?,?,?)", (u, t, p, s, "", fs, pp, pd, sold))


class Conn:
    def __enter__(self):
        return db

    def __exit__(self, *a):
        return False


store._conn = lambda: Conn()
mf.still_showing = lambda rows: rows

sent = []
mf._email_hits = lambda cfg, subject, rows, older=None: sent.append((subject, rows)) or True

best_row = {"url": "u/dupe", "title": "Universal Audio 1176 other", "source_name": "Reverb",
            "deal": {"pct": 30, "delivered": 1100}, "score": 5}
mf.load = lambda: {"deals": [best_row], "rows": []}

cfg = {"telex_list": ["Universal Audio 1176", "Neve 1073"]}
out = mf.reverb_first(cfg, {"u/dupe"})
urls = [r["url"] for r in out]
assert urls == ["u/new", "u/cut"] or urls == ["u/cut", "u/new"], urls
assert any("price cut" in r["mic"]["name"] for r in out)

assert mf.daily_email(cfg) is True
subject, rows = sent[0]
got = [r["url"] for r in rows]
assert subject.startswith("Gear Scout: 2 fresh on Reverb + today's 1 best deal"), subject
assert got[:2] == urls and got[2] == "u/dupe" and len(got) == 3, got

# no Telex list = no Reverb section, old behavior
sent.clear()
assert mf.daily_email({}) is True
assert sent[0][0] == "Gear Scout: today's 1 best deal", sent[0][0]
print("ok")
