from datetime import datetime, timezone

from scrapers import flips

now = datetime(2026, 11, 9, 12, tzinfo=timezone.utc)
items = [
    {"at": "2026-11-02T10:00:00+00:00", "paid": 500, "title": "a"},
    {"at": "2026-11-08T10:00:00Z", "paid": "$250.50", "title": "b"},
    {"at": "2026-03-01T10:00:00+00:00", "paid": 1000, "title": "c"},
    {"at": "2025-11-05T10:00:00+00:00", "paid": 900, "title": "last year"},
    {"at": "garbage", "paid": 100, "title": "bad date"},
    {"at": None, "paid": 100, "title": "no date"},
    {"at": "2026-11-03T10:00:00+00:00", "paid": None, "title": "no paid"},
]
t = flips.spend_totals(items, now)
assert t["month"] == 750.5 and t["month_n"] == 2, t
assert t["year"] == 1750.5 and t["year_n"] == 3, t
assert t["month_name"] == "November", t

z = flips.spend_totals([], now)
assert z["year_n"] == 0 and z["month"] == 0 and z["year"] == 0, z
assert flips.spend_totals(None, now)["year_n"] == 0
print("ok")
