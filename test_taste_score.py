"""Plain checks for scrapers/taste_score.py. Run: python test_taste_score.py"""
from scrapers.taste_score import score, taste_first

stars = ["Neumann U87 Ai large diaphragm mic", "Neumann TLM 103 condenser microphone",
         "Universal Audio 1176 compressor"]

a = score("Neumann U87 condenser microphone", stars)
b = score("Fender Stratocaster electric guitar", stars)
assert 0 <= a <= 100 and 0 <= b <= 100
assert a > b, (a, b)
assert b == 0, b
assert score("Neumann U87", []) == 0
assert score("", stars) == 0
assert score(None, stars) == 0

items = [
    {"title": "Fender Strat", "day": "2026-11-09", "id": 1},
    {"title": "Neumann U87", "day": "2026-11-09", "id": 2},
    {"title": "Fender Tele", "day": "2026-11-09", "id": 3},
    {"title": "Random thing", "day": "2026-11-08", "id": 4},
    {"title": "Universal Audio 1176", "day": "2026-11-08", "id": 5},
]
listed = lambda l: l["day"]
out = taste_first(items, listed, stars)
assert [l["id"] for l in out] == [2, 1, 3, 5, 4], [l["id"] for l in out]
assert len(out) == len(items)
# no stars: order unchanged
assert [l["id"] for l in taste_first(items, listed, [])] == [1, 2, 3, 4, 5]
# ties keep existing order
tie = [{"title": "aaa", "day": "d", "id": i} for i in range(5)]
assert [l["id"] for l in taste_first(tie, listed, stars)] == [0, 1, 2, 3, 4]
print("taste_score OK", a, b)
