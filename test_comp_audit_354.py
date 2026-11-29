import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import comp_sanity_check as c

STUB = {"Neumann U87 mic": "neumann:u87", "Cool Widget thing": "neumann:u87", "No comp item": None}
comp_of = lambda t: STUB.get(t)

rows = [{"title": "Neumann U87 mic", "price": "$2,000"},
        {"title": "Cool Widget thing", "price": "$900"},
        {"title": "No comp item", "price": "$100"},
        {"title": "neumann u87 mic", "price": "$5"},  # duplicate title
        None, 5, {"title": None, "price": "$1"}, {"title": "  "}, {"price": "$3"}]
out = c.audit(rows, comp_of=comp_of)
assert [o["title"] for o in out] == ["Neumann U87 mic", "Cool Widget thing", "No comp item"], out
assert [o["unrelated"] for o in out] == [False, True, False], out
assert out[2]["comp"] == "" and out[0]["price"] == "$2,000"

many = [{"title": "Item %d" % i, "price": "$%d" % (i + 1)} for i in range(50)]
assert len(c.audit(many, comp_of=lambda t: "x:y")) == 20
assert len(c.audit(many, sample=5, comp_of=lambda t: "x:y")) == 5
assert c.audit(many, comp_of=lambda t: "x:y")[0]["title"] == "Item 49"

assert c.audit(None, comp_of=comp_of) == []
assert c.audit([], comp_of=comp_of) == []


def boom(t):
    raise RuntimeError("x")


assert c.audit(many, comp_of=boom) == []

# find() unchanged: only the unrelated one
f = c.find(rows, comp_of=comp_of)
assert [x["title"] for x in f] == ["Cool Widget thing"], f
print("ok")
