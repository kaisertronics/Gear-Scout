import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import desk_shelf

M = desk_shelf.KIND_LABEL["module"]


def c(title, price, url, kind=M):
    return {"title": title, "price": price, "url": url, "desk_kind": kind}


cards = [
    c("Ward Beck M495 EQ module", 400, "a1"),
    c("WardBeck M490 preamp module", 600, "a2"),
    c("Ward Beck EQ module no price", None, "a3"),
    c("Neve 1073 channel strip", 1000, "b1"),
    c("Neve 1084 EQ module", 1200, "b2"),
    c("Neve 1081 module", "$800", "b3"),
    c("Neve 33114 module", None, "b4"),
    c("SSL 4000 E channel strip", 900, "s1"),                 # only one priced: no set
    c("API 550 EQ module", 500, "p1", kind="Whole console"),  # wrong kind
    c("API 550 EQ module", 500, "p2", kind="Whole console"),
]
got = desk_shelf.module_sets(cards)
assert [g["maker"] for g in got] == ["Neve", "Ward Beck"], got
n, w = got
assert n["count"] == 4 and n["total"] == 3000 and n["unpriced"] == 1, n
assert w["count"] == 3 and w["total"] == 1000 and w["unpriced"] == 1 and len(w["items"]) == 2, w
assert w["items"][0] == {"title": "Ward Beck M495 EQ module", "url": "a1", "price": 400}, w["items"]
assert desk_shelf._maker("wardbeck x") == "Ward Beck" and desk_shelf._maker("WARD BECK x") == "Ward Beck"
assert desk_shelf._maker("Solid State Logic module") == "SSL"
assert desk_shelf.module_sets([]) == [] and desk_shelf.module_sets(None) == []
assert desk_shelf.module_sets("junk") == [] and desk_shelf.module_sets([1, None, {"title": 5}]) == []
assert desk_shelf.module_sets(5) == []
print("OK")
