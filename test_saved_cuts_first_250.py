"""Saved page: most price cuts first (pure helper). Plain asserts."""
from scrapers import cut_streak as CS

L = [{"global_id": g} for g in "abcde"]
hist = {
    "b": [("t1", 100), ("t2", 90), ("t3", 80)],           # 2 cuts
    "d": [("t1", 100), ("t2", 90), ("t3", 95), ("t4", 85), ("t5", 70)],  # 3 cuts
    "c": [("t1", 100), ("t2", 90)],                       # 1 cut
    "e": [("t1", 100), ("t2", 120)],                      # raise, 0 cuts
}

out = [l["global_id"] for l in CS.sort_most_cuts_first(L, hist)]
assert out == ["d", "b", "c", "a", "e"], out
assert [l["global_id"] for l in CS.sort_most_cuts_first(L, {})] == list("abcde")
assert CS.sort_most_cuts_first([], hist) == []
assert CS.sort_most_cuts_first(None, None) == []
assert [l["global_id"] for l in L] == list("abcde")  # input untouched
print("ok")
