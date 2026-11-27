"""Tests for scrapers/cheapest_copy.py with fake rows (no database, no network)."""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import cheapest_copy as cc

NOW = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)


def key(t):
    t = (t or "").lower()
    for k in ("1176", "la-2a", "sm7b"):
        if k in t:
            return k
    return None


VAL = {"1176": 2000.0, "la-2a": 3000.0}
stars = [{"title": "Universal Audio 1176LN"}, {"title": "Teletronix LA-2A", "sold": 1}, {"title": "Shure SM7B"},
         {"title": "Random thing"}]
live = [
    {"title": "UA 1176 rev", "url": "u1", "price": "$1,600", "source_name": "Reverb - US", "posted_at": "2026-11-24T10:00:00+00:00"},
    {"title": "1176 clone", "url": "u2", "price": 1500, "source_name": "Craigslist - Seattle", "first_seen": "2026-11-26T08:00:00+00:00"},
    {"title": "1176 cheap but sold", "url": "u3", "price": 900, "sold": 1},
    {"title": "1176 hidden", "url": "u4", "price": 800, "hidden": 1},
    {"title": "1176 zero", "url": "u5", "price": 0},
    {"title": "LA-2A leveler", "url": "u6", "price": 3300, "source_name": "eBay"},
    {"title": "SM7B", "url": "u7", "price": 250, "source_name": "FB Marketplace"},
    {"title": "Unrelated 1073", "url": "u8", "price": 100},
]
out = cc.board(stars, live, key, VAL.get, 8, NOW)
by = {o["model"]: o for o in out}
assert len(out) == 3, out
assert by["Universal Audio 1176LN"]["url"] == "u2" and by["Universal Audio 1176LN"]["pct_under"] == 25
assert by["Universal Audio 1176LN"]["source"] == "Craigslist" and by["Universal Audio 1176LN"]["age"] == "today"
assert by["Teletronix LA-2A"]["pct_under"] == -10  # sold star, model still wanted, over value
assert by["Shure SM7B"]["pct_under"] is None
assert out[0]["model"] == "Universal Audio 1176LN" and out[-1]["pct_under"] is None  # ordering
assert cc.age_text(live[0], NOW) == "2 days ago"
assert cc.board([], live, key, VAL.get) == []
assert cc.board(stars, [], key, VAL.get) == []
many = [{"title": f"M{i}"} for i in range(12)]
assert len(cc.board(many, [{"title": f"M{i} x", "url": f"x{i}", "price": 10 + i} for i in range(12)],
                    lambda t: t.split()[0], None)) == 8
print("ok")
