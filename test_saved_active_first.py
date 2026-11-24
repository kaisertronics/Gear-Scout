"""Saved page: active sellers first (pure helper). Plain asserts."""
from scrapers import seller_activity as SA

L = [{"global_id": g} for g in "abcde"]
lines = {"b": "Active seller: price changed today",
         "d": "Active seller: price changed 3 days ago",
         "c": "Quiet seller: price unchanged for 20 days"}

out = [l["global_id"] for l in SA.sort_active_first(L, lines)]
assert out == ["b", "d", "a", "c", "e"], out
assert [l["global_id"] for l in SA.sort_active_first(L, {})] == list("abcde")
assert SA.sort_active_first([], lines) == []
assert SA.sort_active_first(None, None) == []
assert [l["global_id"] for l in L] == list("abcde")  # input untouched
print("ok")
