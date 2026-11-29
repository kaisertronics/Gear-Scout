from datetime import date
from scrapers import swap_meets as s, geo

cfg = {"home_zip": "10001"}
if not geo.zip_coords("10001"):
    print("SKIP (no zip data)")
    raise SystemExit(0)
today = date(2026, 11, 29)
E = [
    {"name": "Far future", "date": "2026-12-20", "city": "Newark", "zip": "07102"},
    {"name": "Today", "date": "2026-11-29", "city": "Brooklyn", "zip": "11201", "url": "http://x"},
    {"name": "Past", "date": "2026-11-28", "city": "Brooklyn", "zip": "11201"},
    {"name": "Too far", "date": "2026-12-01", "city": "LA", "zip": "90001"},
    {"name": "No zip", "date": "2026-12-01", "city": "Nowhere"},
    {"name": "Bad date", "date": "soon", "city": "x", "zip": "11201"},
    None, 5, {"date": "2026-12-01", "zip": "11201"},
]
r = s.upcoming(cfg, today=today, entries=E)
assert [x["name"] for x in r] == ["Today", "Far future"], r
assert all(isinstance(x["miles"], int) and x["miles"] <= 150 for x in r), r
assert r[0]["days_away"] == 0 and r[1]["days_away"] == 21, r
assert s.upcoming(cfg, today=today, entries=[]) == []
assert s.upcoming({}, today=today, entries=E) == []
assert s.upcoming(cfg, today=today, path="/nonexistent/swap_meets.json") == []
print("PASS")
