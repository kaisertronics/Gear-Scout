import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.buy_plan import best_mix


def c(item, price):
    return {"item": item, "price": price}


def names(r):
    return [x["item"] for x in r["picked"]]


def main():
    r = best_mix([c("a", 500), c("b", 700), c("c", 900)], 1300)
    assert names(r) == ["a", "b"] and r["total"] == 1200 and r["left_over"] == 100, r
    assert names(best_mix([c("a", 500), c("b", 700), c("c", 900)], 5000)) == ["a", "b", "c"]
    # most items first, even if one big item has higher value
    r = best_mix([c("big", 1000), c("s1", 400), c("s2", 500)], 1000)
    assert names(r) == ["s1", "s2"], r
    # same count: higher total wins
    r = best_mix([c("a", 300), c("b", 800), c("c", 600)], 1000)
    assert sorted(names(r)) == ["a", "c"] and r["total"] == 900, r
    r = best_mix([c("a", 300), c("b", 600), c("c", 650)], 1000)
    assert sorted(names(r)) == ["a", "c"] and r["total"] == 950, r
    # empty and nothing affordable
    r = best_mix([], 1000)
    assert r == {"picked": [], "total": 0, "left_over": 1000, "skipped": []}, r
    r = best_mix([c("a", 1500)], 1000)
    assert r["picked"] == [] and names({"picked": r["skipped"]}) == ["a"] and r["left_over"] == 1000
    # bad prices and bad cash do not crash
    r = best_mix([c("a", None), c("b", "x"), c("c", 0), c("d", 100)], 200)
    assert names(r) == ["d"] and len(r["skipped"]) == 3, r
    assert best_mix([c("a", 10)], None)["picked"] == []
    assert best_mix(None, 100)["picked"] == []
    # exact tie: equal count and total keeps earlier items
    r = best_mix([c("a", 500), c("b", 500), c("c", 500)], 1000)
    assert names(r) == ["a", "b"] and r["left_over"] == 0, r
    # never over cash
    r = best_mix([c("a", 600), c("b", 600)], 1000)
    assert len(r["picked"]) == 1 and r["total"] <= 1000
    print("test_buy_plan: all passed")


main()
