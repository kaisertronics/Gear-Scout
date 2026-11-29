from datetime import datetime, timedelta, timezone
from scrapers import successor_dip as h

now = datetime(2026, 11, 28, tzinfo=timezone.utc)
iso = lambda d: (now - timedelta(days=d)).isoformat()
pairs = [
    ("Dip pair", "shure sm7b", "sm7db"),
    ("Flat pair", "genelec 8030a", "genelec 8030c"),
    ("Thin pair", "rode nt1-a", "nt1 5th"),
]
rows = []
for d, p in [(2, "$300"), (5, "$310"), (9, "$290"), (35, "$400"), (40, "$410"), (50, "$390")]:
    rows.append({"title": "Shure SM7B mic", "price": p, "first_seen": iso(d)})
rows.append({"title": "Shure SM7dB new", "price": "$50", "first_seen": iso(3)})  # new model: ignored
for d, p in [(2, "$800"), (6, "$810"), (10, "$790"), (33, "$800"), (45, "$820"), (55, "$780")]:
    rows.append({"title": "Genelec 8030A pair", "price": p, "first_seen": iso(d)})
rows += [{"title": "Rode NT1-A", "price": "$100", "first_seen": iso(1)}, {"title": "Rode NT1-A", "price": "$90", "first_seen": iso(40)}]
rows += [{"title": "Shure SM7B", "price": "bad", "first_seen": "bad date"}, None, 5, {"title": None}]
r = {x["label"]: x for x in h.find(pairs, rows, now=now)}
assert r["Dip pair"]["status"] == "dip", r
assert r["Dip pair"]["recent"] == 300 and r["Dip pair"]["before"] == 400, r
assert r["Dip pair"]["drop_pct"] == 25.0, r
assert r["Flat pair"]["status"] == "ok", r
assert r["Thin pair"]["status"] == "thin" and r["Thin pair"]["recent"] is None, r
assert h.find([], rows) == [] and h.find(None, None) == []
print("PASS")
