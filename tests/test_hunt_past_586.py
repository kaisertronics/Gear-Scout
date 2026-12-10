"""Item 586: past ads under an empty Hunt lane. Pure function, no database.

Run (inside the dashboard container, files copied to /tmp/gs):
    docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/test_hunt_past_586.py
"""
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import hunt_board as HB  # noqa: E402

now = datetime.now(timezone.utc)
def ago(d):
    return (now - timedelta(days=d)).isoformat()

rows = [
    {"title": "Neumann U87 Ai " + "x" * 80, "price": "$2,500", "w": ago(3), "sold": 1},
    {"title": "Neumann U87", "price": "$1,900", "w": ago(5), "sold": 0},
    {"title": "Neumann U87", "price": "$1,900", "w": ago(6), "sold": 0},        # same title and price
    {"title": "Neumann U87 case", "price": "$10", "w": ago(1), "sold": 0},       # under $20
    {"title": "Neumann U87 wanted", "price": None, "w": ago(1), "sold": 0},      # no price
    {"title": "Neumann U87 A", "price": "$2,000", "w": ago(10), "sold": 0},
    {"title": "Neumann U87 B", "price": "$2,100", "w": ago(20), "sold": 0},      # fourth, cut by the limit
]
p = HB.past_pick(rows, now)
assert len(p) == 3, p
assert [x["days"] for x in p] == [3, 5, 10], p
assert p[0]["sold"] is True and p[1]["sold"] is False
assert len(p[0]["title"]) <= 60 and p[0]["title"].endswith("..."), p[0]
assert p[1]["price"] == 1900
line = HB.past_line(p[0])
assert "$2,500" in line and "3 days ago" in line and line.endswith(", sold"), line
assert HB.past_line(p[1]).endswith("5 days ago")
assert HB.past_pick([], now) == [] and HB.past_pick(None, now) == []
print("ok")
