"""Pure-function test for scrapers/brand_fit.py (fake rows, no database)."""
from scrapers import brand_fit as bf

BRANDS = ("neumann", "shure", "behringer")


def brand_of(title):
    t = (title or "").lower()
    for b in BRANDS:
        if b in t:
            return b
    return None


rows = [
    ("Neumann U87", 1, 0), ("Neumann TLM103", 1, 0), ("Neumann KM84", 1, 0), ("Neumann X", 0, 1),
    ("Shure SM7B", 1, 0), ("Shure SM57", 0, 1),                      # one star only
    ("Behringer X32", 0, 1), ("Behringer Y", 1, 0), ("Behringer Z", 1, 0), ("Behringer Q", 0, 1),
    ("Behringer W", 0, 1), ("Mystery box", 1, 0),
]
scores = bf.compute_scores(rows, brand_of)
assert scores == {"neumann": 2}, scores   # 3 stars - 1 hide; shure lacks evidence; behringer net 0

assert bf.fit_label({"title": "Neumann U67"}, scores, brand_of) == "Good fit"
assert bf.fit_label({"title": "Shure Beta 58"}, scores, brand_of) is None
assert bf.fit_label({"title": None}, scores, brand_of) is None

items = [{"title": "Shure A"}, {"title": "Neumann B"}, {"title": "Behringer C"}, {"title": "Neumann D"}]
out = bf.best_fit_first(items, scores, brand_of)
assert [x["title"] for x in out] == ["Neumann B", "Neumann D", "Shure A", "Behringer C"], out
assert len(out) == len(items)
assert bf.best_fit_first(items, {}, brand_of) == items
print("brand_fit tests passed")
