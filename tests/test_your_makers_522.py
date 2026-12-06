import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers.your_makers import qualifying_makers, pick

brand = lambda t: {"ua": "universal-audio", "neve": "neve", "api": "api"}.get((t or "").split()[0].lower())

# only makers with 2+ stars
m = qualifying_makers(["ua apollo", "ua 610", "neve 1073", "zzz thing"], brand)
assert m == {"universal-audio": 2}, m
assert qualifying_makers([], brand) == {} and qualifying_makers(None, brand) == {}

rows = [
    {"url": "1", "title": "ua apollo x8", "first_seen": "2026-12-05"},
    {"url": "2", "title": "ua 610 old", "first_seen": "2026-12-06"},
    {"url": "3", "title": "ua hidden", "first_seen": "2026-12-06", "hidden": 1},
    {"url": "4", "title": "ua starred", "first_seen": "2026-12-06", "favorite": 1},
    {"url": "5", "title": "neve 1073", "first_seen": "2026-12-06"},      # only 1 star: not a qualifying maker
    {"url": "2", "title": "ua 610 old", "first_seen": "2026-12-06"},      # duplicate link
    {"url": "6", "title": "ua sold", "first_seen": "2026-12-06", "sold": 1},
]
out = pick(rows, m, brand)
assert [r["url"] for r in out] == ["2", "1"], out  # newest first
assert pick(rows, {}, brand) == []
assert len(pick(rows * 5, m, brand, limit=1)) == 1
# more stars first, and makers take turns
m2 = {"universal-audio": 2, "neve": 5}
assert pick(rows, m2, brand)[0]["url"] == "5"
assert [r["url"] for r in pick(rows, m2, brand)] == ["5", "2", "1"]
# garbage safe
assert pick(None, m, brand) == []
print("ok")
