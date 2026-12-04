"""Plain script: python3 tests/test_cheap_bin_476.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.cheap_bin import split_cheap

is_mic = lambda l: "mic" in (l.get("title") or "").lower()
rows = [
    {"title": "Cheap pedal", "price": "$100"},
    {"title": "Neve 1073", "price": "$1,500"},
    {"title": "Cheap mic", "price": "$80"},
    {"title": "Flagged", "price": "$90", "mic": True},
    {"title": "Starred", "price": "$60", "favorite": True},
    {"title": "Zero", "price": "$0"},
    {"title": "Ask", "price": "ask"},
    {"title": "None", "price": None},
    {"title": "Edge", "price": "$250"},
    {"title": "Just under", "price": "$249"},
    {"title": "Canadian", "price": "C$100"},
]
main, cheap = split_cheap(rows, is_mic)
assert [l["title"] for l in cheap] == ["Cheap pedal", "Just under", "Canadian"], cheap
assert len(main) + len(cheap) == len(rows)
assert [l["title"] for l in main][:2] == ["Neve 1073", "Cheap mic"]
assert split_cheap([], is_mic) == ([], [])
assert split_cheap(None, is_mic) == ([], [])
assert split_cheap([{"title": "x", "price": "$5"}], lambda l: 1 / 0) == ([{"title": "x", "price": "$5"}], [])
print("ok")
