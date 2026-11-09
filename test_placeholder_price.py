import sys
sys.path.insert(0, ".")
from scrapers import placeholder_price as pp

vals = {"Neumann TLM 103": 600.0}
fake = lambda t: (vals.get(t), 5)

ok = True
def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    ok = ok and cond

check("TLM 103 at $1 is placeholder", pp.is_placeholder("Neumann TLM 103", "$1", fake))
check("TLM 103 at $300 unchanged", not pp.is_placeholder("Neumann TLM 103", "$300", fake))
check("$1 cable (no $200 value) unchanged", not pp.is_placeholder("XLR cable 10ft", "$1", fake))
l = {"title": "Neumann TLM 103", "price": "$1", "url": "u", "comp": {"pct": 99}, "is_deal": True}
m = pp.mask(l, fake)
check("masked shows ask label", m["price_ask"] == pp.LABEL and m["price"] is None and m["comp"] is None and not m["is_deal"])
check("original not mutated", l["price"] == "$1")
l2 = {"title": "Neumann TLM 103", "price": "$300", "comp": {"pct": 50}}
check("real price card same object", pp.mask(l2, fake) is l2)
sys.exit(0 if ok else 1)
