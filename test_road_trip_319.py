"""Tests for scrapers/road_trip.py (item 319) with fake rows. Run: python test_road_trip_319.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import road_trip as rt

KEY = lambda t: (t or "").lower().split()[0] if t else None  # first word = model
STARS = [{"title": "Neve 1073"}, {"title": "Distressor EL8"}, {"title": "Manley Voxbox"}]


def ad(title, price, loc, url, src="FB Marketplace — Texas", **kw):
    return dict(title=title, price=price, location=loc, url=url, source_name=src,
                first_seen="2026-11-26T10:00:00+00:00", **kw)


fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


check("area_key tidy", rt.area_key("Listed In Oceanside, CA") == "oceanside, ca")
check("area_key drops @ part", rt.area_key("Austin, TX @ 5mi") == "austin, tx")
check("area_key empty", rt.area_key(None) == "" and rt.area_key("  ") == "")

rows = [
    ad("Neve 1073 pair", 1500, "Austin, TX", "u1"),
    ad("Distressor mint", 900, "austin, tx", "u2", src="Craigslist — austin"),
    ad("Manley rack", 1200, "Dallas, TX", "u3"),                       # alone in Dallas
    ad("Neve cheap", 300, "Dallas, TX", "u4"),                         # under budget
    ad("Neve big", 5000, "Dallas, TX", "u5"),                          # over budget
    ad("Random thing", 800, "Austin, TX", "u6"),                       # not starred
    ad("Neve ebay", 800, "Austin, TX", "u7", src="eBay"),              # ships, not local
    ad("Neve sold", 800, "Austin, TX", "u8", sold=1),                  # sold
    ad("Neve nowhere", 800, "", "u9"),                                 # no place
    ad("Neve dupe", 1500, "Austin, TX", "u1"),                         # same link twice
]
out = rt.trips(STARS, rows, KEY)
check("one trip", len(out) == 1)
check("trip is Austin", out and out[0]["area"] == "Austin, TX")
check("two ads, cheapest first", out and [a["url"] for a in out[0]["ads"]] == ["u2", "u1"])
check("total", out and out[0]["total"] == 2400 and out[0]["count"] == 2)
check("model shown is the starred one", out and out[0]["ads"][0]["model"] == "Distressor EL8")

check("no stars -> nothing", rt.trips([], rows, KEY) == [])
check("empty rows -> nothing", rt.trips(STARS, [], KEY) == [])
check("single ads -> nothing", rt.trips(STARS, rows[2:3], KEY) == [])

many = [ad(f"Neve {i}", 600 + i, "Reno, NV", f"m{i}") for i in range(6)] + \
       [ad("Distressor x", 700, "Sparks, NV", "s1"), ad("Distressor y", 710, "Sparks, NV", "s2")]
o2 = rt.trips(STARS, many, KEY, per_trip=3)
check("bigger trip first", [t["area"] for t in o2] == ["Reno, NV", "Sparks, NV"])
check("per_trip cap but count true", o2[0]["count"] == 6 and len(o2[0]["ads"]) == 3)
check("limit", len(rt.trips(STARS, many, KEY, limit=1)) == 1)

print("FAILED: %s" % fails if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
