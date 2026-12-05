"""Plain script: python3 tests/test_bench_tech_486.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.bench_tech import is_vintage, rank_shops, draft

for t in ("Ward Beck M440 console", "Studer A80 tape machine", "Neve 1073 preamp", "API 550A EQ",
          "Neumann U47 mic", "Urei 1176 LN", "Teletronix LA-2A", "Fairchild 670", "Pultec EQP-1A"):
    assert is_vintage(t), t
for t in ("Behringer X32", "Rapid fire pistol", "Shure SM58", "", None, "Therapist chair"):
    assert not is_vintage(t), t

shops = [
    {"name": "Zed Audio", "city": "Dallas, TX"},
    {"name": "Bravo Bench", "city": "Austin, TX"},
    {"name": "Alpha Repair", "city": "Boise, ID"},
    {"name": "Austin Amps", "city": "Austin, TX"},
    {"name": "Cedar Tech", "city": "Waco, TX"},
]
r = [s["name"] for s in rank_shops(shops, "Austin, TX @ 12 mi")]
assert r[:2] == ["Austin Amps", "Bravo Bench"], r
assert r[2:4] == ["Cedar Tech", "Zed Audio"], r
assert r[4] == "Alpha Repair", r
assert len(rank_shops(shops, "")) == 5
assert rank_shops(None, "Austin") == []
assert len(shops) == 5 and shops[0]["name"] == "Zed Audio"  # input untouched

d = draft("Neve 1073 preamp")
assert "Neve 1073 preamp" in d and "bench check" in d and "quote" in d
assert "$" not in d
assert "vintage" in draft("")
print("ok")
