"""Plain script: python3 tests/test_spread_note_534.py"""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.spread_note import annotate, annotate_many

NOW = datetime.now(timezone.utc).isoformat()


def ad(title, price, url, **kw):
    d = {"title": title, "price": price, "url": url, "source_name": "Craigslist",
         "first_seen": NOW, "last_seen": NOW, "posted_at": NOW}
    d.update(kw)
    return d


a = ad("Sony C-37P Microphone", "$1,800", "http://x/a")
b = ad("Sony C-37P Microphone", "$2,300", "http://x/b")
out = annotate([a, b])
assert "spread_note" not in out[0], out[0]
assert out[1]["spread_note"]["url"] == "http://x/a"
assert out[1]["spread_note"]["text"] == "Cheaper one: $1,800", out[1]["spread_note"]
assert "spread_note" not in b and "spread_note" not in a  # inputs untouched

# across several lists on one page
l1, l2 = annotate_many([a], [b])
assert "spread_note" not in l1[0] and "spread_note" in l2[0]

# gap under 15%: no note
c = ad("Sony C-37P Microphone", "$2,000", "http://x/c")
assert "spread_note" not in annotate([a, c])[1]

# lots, pairs, sold, hidden, stale, different model, same url: no note
for bad in (ad("Sony C-37P Microphone pair", "$2,300", "http://x/p"),
            ad("Lot of 3 Sony C-37P Microphone", "$2,300", "http://x/l"),
            ad("Sony C-37P Microphone", "$2,300", "http://x/s", sold=True),
            ad("Sony C-37P Microphone", "$2,300", "http://x/h", hidden=True),
            ad("Sony C-37P Microphone", "$2,300", "http://x/old", first_seen="2020-01-01T00:00:00+00:00",
               last_seen="2020-01-01T00:00:00+00:00", posted_at="2020-01-01T00:00:00+00:00"),
            ad("Neumann U87 Microphone", "$2,300", "http://x/n"),
            ad("Sony C-37P Microphone", "$2,300", "http://x/a")):
    assert "spread_note" not in annotate([a, bad])[1], bad["title"]

# a pair/lot or stale ad is never offered as the "cheaper one"
cheap_pair = ad("Sony C-37P Microphone pair", "$1,000", "http://x/cp")
assert "spread_note" not in annotate([cheap_pair, b])[1]
stale = ad("Sony C-37P Microphone", "$1,000", "http://x/st", first_seen="2020-01-01T00:00:00+00:00",
           last_seen="2020-01-01T00:00:00+00:00", posted_at="2020-01-01T00:00:00+00:00")
assert "spread_note" not in annotate([stale, b])[1]

# garbage never raises
assert annotate([None, {}, {"title": 5}]) == [None, {}, {"title": 5}]
print("ok")
