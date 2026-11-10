"""Buy-sheet matcher: pure checks, no database or network. Run: python3 test_buy_sheet.py"""
from scrapers import buy_sheet as B


def row(url, title, price, **kw):
    return dict(url=url, title=title, price=price, source_name=kw.pop("source_name", "Craigslist Seattle"), **kw)


def cost(r):
    return float(r["price"].replace("$", "").replace(",", ""))


rows = [
    row("a", "Neumann U87 Ai microphone", "$1,300"),
    row("b", "Neumann U87 Ai with shockmount", "$1,100"),
    row("c", "U87 style large diaphragm condenser", "$200"),
    row("d", "Neumann U87 shock mount SG2 only", "$150"),
    row("e", "Empirical Labs Distressor EL8", "$1,500", source_name="Reverb"),
    row("f", "Distressor EL8X", "$1,200", country="CA"),
    row("g", "Teletronix LA-2A reissue", "$1,900", hidden=1),
    row("h", "Pultec EQP-1A style tube EQ", "$900"),
    row("i", "Fairchild 670 style compressor clone", "$1,800"),
    row("j", "Distressor plugin software", "$900"),
    row("k", "Pultec EQP-1A", "C$1,200", source_name="eBay"),
]
out = B.pick(rows, lambda t: 2000.0, lambda t: True, cost)
by = {o["item"]: o for o in out}

assert [o["item"] for o in out] == [i["item"] for i in B.ITEMS], "one line per item, in sheet order"
u87 = by["Neumann U87"]
assert u87["listing"]["url"] == "b", "cheapest real U87 wins (not the style clone, not the shockmount)"
assert [x["url"] for x in u87["alts"]] == ["a"]
assert u87["pct"] == round((1 - 1100 / 2000) * 100) == 45
assert by["Empirical Labs Distressor"]["listing"]["url"] == "e", "Canadian and software ads are excluded"
assert by["Teletronix LA-2A"]["listing"] is None and by["Teletronix LA-2A"]["pct"] is None, "hidden ad -> none"
assert by["Pultec EQP-1A style"]["listing"]["url"] == "h", "C$ ad excluded, clone kept"
assert by["Fairchild-style (670 / 660 and clones)"]["listing"]["url"] == "i"

# thin / missing value: still listed, no percent
out2 = B.pick(rows[:1], lambda t: None, lambda t: True, cost)
assert out2[0]["listing"]["url"] == "a" and out2[0]["pct"] is None
# price floor: a $50 "LA-2A" is a part or a scam, not a unit
assert B.classify("Teletronix LA-2A", 50) is None
assert B.classify("Teletronix LA-2A", 1500)["key"] == "la2a"
print("ok")
