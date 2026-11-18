import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.enrich import model_key, parse_price
from scrapers.home_new_filter import fold_model_stacks

DAY = "2026-11-18 10:00:00"


def ad(t, price, **k):
    d = {"title": t, "url": "http://x/" + t, "price": price, "first_seen": DAY}
    d.update(k)
    return d


def fold(items):
    return fold_model_stacks(items, model_key, lambda l: parse_price(l.get("price")))


A = "Empirical Labs Distressor EL8"
B = "Empirical Labs Distressor EL8 compressor"
assert model_key(A) and model_key(A) == model_key(B), (model_key(A), model_key(B))

# two similar-price ads fold: cheaper stays, pricier in stack
kept, stacks = fold([ad(A, "$1,500"), ad(B, "$1,400")])
assert [l["title"] for l in kept] == [B], kept
assert len(stacks) == 1 and [l["title"] for l in stacks[0]["items"]] == [A], stacks

# pair vs single stays apart
kept, stacks = fold([ad(A, "$1,500"), ad("Empirical Labs Distressor EL8 matched pair", "$1,450")])
assert len(kept) == 2 and not stacks

# two pairs may fold
kept, stacks = fold([ad(A + " pair", "$1,500"), ad(A + " matched pair", "$1,450")])
assert len(kept) == 1 and len(stacks) == 1

# 30%+ gap stays apart (1000 vs 1500 is 33% below); 25% gap folds
kept, stacks = fold([ad(A, "$1,000"), ad(B, "$1,500")])
assert len(kept) == 2 and not stacks
kept, stacks = fold([ad(A, "$1,125"), ad(B, "$1,500")])
assert len(kept) == 1 and len(stacks) == 1

# unknown price stays apart
kept, stacks = fold([ad(A, None), ad(B, "$1,400")])
assert len(kept) == 2 and not stacks

# different days stay apart
kept, stacks = fold([ad(A, "$1,400"), ad(B, "$1,400", first_seen="2026-11-17 10:00:00")])
assert len(kept) == 2 and not stacks

# mic / favorite never fold
kept, stacks = fold([ad(A, "$1,400", mic={"target": "x"}), ad(B, "$1,400")])
assert len(kept) == 2 and not stacks
kept, stacks = fold([ad(A, "$1,400", favorite=True), ad(B, "$1,400")])
assert len(kept) == 2 and not stacks

# existing 3-ad behaviour: two cheapest stay, one folds (even with big price gaps)
kept, stacks = fold([ad(A, "$1,500"), ad(B, "$1,000"), ad(A + " rack", "$1,200")])
assert len(kept) == 2 and len(stacks) == 1 and len(stacks[0]["items"]) == 1
assert stacks[0]["items"][0]["price"] == "$1,500"

print("test_two_fold OK")
