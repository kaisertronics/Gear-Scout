import time
from scrapers import trade_swap as ts

ITEMS = [
    {"title": "Neve 1073 Preamp", "status": "bought"},
    {"title": "SM57", "status": "bought"},
    {"title": "LA-2A", "status": "bought"},
    {"title": "Sold thing", "status": "sold"},
    {"title": "No value", "status": "bought"},
]
VALS = {"Neve 1073 Preamp": 1000, "SM57": 80, "LA-2A": 2500}


def vf(t):
    return (VALS.get(t), 3 if t in VALS else 0)


def fresh():
    ts._cache.update({"at": 0.0, "owned": None})


fresh()
r = ts.suggestions({"price": 900}, lambda: ITEMS, vf)
assert [x["title"] for x in r] == ["Neve 1073 Preamp", "SM57"], r
assert r[0]["value"] == 1000
fresh()
r = ts.suggestions({"price": "$500"}, lambda: ITEMS, vf)
assert [x["title"] for x in r] == ["SM57"], r
fresh()
r = ts.suggestions({"title": "x"}, lambda: ITEMS, vf)
assert [x["title"] for x in r] == ["LA-2A", "Neve 1073 Preamp"], r
fresh()
assert ts.suggestions({"price": 100}, lambda: [], vf) == []


def boom():
    raise RuntimeError("x")


fresh()
assert ts.suggestions({"price": 100}, boom, vf) == []
assert ts.suggestions(None, lambda: ITEMS, vf) == []
# cache: second call with a different loader still uses the cached list
fresh()
ts.suggestions({"price": 900}, lambda: ITEMS, vf)
assert ts.suggestions({"price": 900}, lambda: [], vf)
print("ok")
