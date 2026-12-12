"""Plain script: python3 tests/test_usual_range_615.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import sweet_spot as S

brand = lambda t: "neve" if t and "neve" in t.lower() else None
stars = [{"title": "Neve 1073", "price": p} for p in (800, 900, 1000, 1100)]
bm = S.bands(stars, brand)
assert "neve" in bm
lo, hi = bm["neve"]

# in band
assert S.in_band({"title": "Neve 1084", "price": 950}, bm, brand) is True
# out of band
assert S.in_band({"title": "Neve 1084", "price": 3000}, bm, brand) is False
assert S.in_band({"title": "Neve 1084", "price": 100}, bm, brand) is False
# fewer than 3 stars -> no band -> False
bm2 = S.bands(stars[:2], brand)
assert bm2 == {}
assert S.in_band({"title": "Neve 1084", "price": 900}, bm2, brand) is False
# missing price / unknown maker
assert S.in_band({"title": "Neve 1084", "price": None}, bm, brand) is False
assert S.in_band({"title": "Neve 1084"}, bm, brand) is False
assert S.in_band({"title": "Other thing", "price": 900}, bm, brand) is False

# tag helper sets flags in place and never reorders
items = [{"title": "Neve A", "price": 950}, {"title": "Neve B", "price": None}]
S.tag_usual_range(items, bm, brand)
assert [x["usual_range"] for x in items] == [True, False]
assert [x["title"] for x in items] == ["Neve A", "Neve B"]
print("ok")
