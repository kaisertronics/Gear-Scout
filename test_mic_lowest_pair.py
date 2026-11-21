"""Pairs/bundles/lots must never be a model's "Lowest" ad."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.models import is_multi_unit

assert is_multi_unit("Pair of Neumann U87", None)
assert is_multi_unit("Matched pair Neumann KM184", "")
assert not is_multi_unit("Neumann U87 Ai large diaphragm mic", "great shape")

# Same pick rule as dashboard.py (ls is cheapest first)
ads = [
    {"title": "Pair of Neumann U87", "price": "$1,800"},
    {"title": "Neumann U87 Ai", "price": "$2,000"},
    {"title": "Neumann U87 mint", "price": "$2,200"},
]
best = ads[0]
for l in ads:
    if is_multi_unit(best.get("title"), best.get("description")) and not is_multi_unit(l.get("title"), l.get("description")):
        best = l
assert best["title"] == "Neumann U87 Ai", best
only_pairs = [{"title": "Pair of Neumann U87"}, {"title": "2x Neumann U87"}]
b = only_pairs[0]
assert is_multi_unit(b.get("title"), b.get("description"))  # so no tag
print("ok")
