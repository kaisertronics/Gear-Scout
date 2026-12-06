import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers import trip_route

assert trip_route.plan([]) is None
assert trip_route.plan([{"place": "", "miles": 5}]) is None

rows = [
    {"place": "Tacoma", "miles": 30.0, "band": "15 to 40 miles"},
    {"place": "Renton", "miles": 10.0, "band": "Under 15 miles"},
    {"place": "renton", "miles": 11.0, "band": "Under 15 miles"},
    {"place": "", "miles": 1},
    {"place": "Olympia", "miles": 60.0, "band": "40 to 100 miles"},
]
p = trip_route.plan(rows)
assert [s["town"] for s in p["stops"]] == ["Renton", "Tacoma", "Olympia"], p
assert [s["ads"] for s in p["stops"]] == [2, 1, 1]
assert p["total_miles"] == 120 and abs(p["hours"] - 3.0) < 1e-9 and abs(p["gas"] - 24.0) < 1e-9
assert p["rough"] is True

# missing distances fall back to band order
q = trip_route.plan([
    {"place": "Far Town", "miles": None, "band": "40 to 100 miles"},
    {"place": "Near Town", "miles": None, "band": "Under 15 miles"},
])
assert [s["town"] for s in q["stops"]] == ["Near Town", "Far Town"]
assert q["stops"][0]["guessed"] and q["total_miles"] == 140

# no distance and no band: still listed, no totals
z = trip_route.plan([{"place": "Somewhere"}])
assert z["stops"][0]["town"] == "Somewhere" and z["total_miles"] is None
print("ok")
