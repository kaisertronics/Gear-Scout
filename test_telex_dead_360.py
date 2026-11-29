from datetime import datetime, timedelta, timezone
from scrapers import telex_dead_terms as h

now = datetime(2026, 11, 28, tzinfo=timezone.utc)
iso = lambda d: (now - timedelta(days=d)).isoformat()
entries = ["Neve 1073", "lexicon 300, lexicon 480", "Old Gear", "Never Seen", "  ", None]
matches = [
    ("Neve 1073", iso(2)), ("Neve 1073", iso(200)),
    ("lexicon 300", iso(90)), ("lexicon 480", iso(10)),
    ("old gear", iso(45)), ("Old Gear", iso(60)),
    ("x", "bad date"), ("y", None), None, 5,
]
r = h.find(entries, matches, now=now)
terms = [x["term"] for x in r]
assert terms == ["Never Seen", "Old Gear"], r
assert r[0]["last"] == "never"
assert r[1]["last"] == (now - timedelta(days=45)).strftime("%Y-%m-%d"), r
assert len(h.find(["t%d" % i for i in range(50)], [], now=now)) == 30
assert h.find([], []) == [] and h.find(None, None) == []
print("PASS")
