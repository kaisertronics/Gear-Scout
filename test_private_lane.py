import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import private_lane as pl

shop = lambda c: c.get("shop", False)


def card(t, day, s=False):
    return {"title": t, "first_seen": day + "T10:00:00+00:00", "shop": s}


a = [card("S1", "2026-11-21", True), card("P1", "2026-11-21"), card("S2", "2026-11-20", True),
     card("P2", "2026-11-20"), card("P3", "2026-11-21")]
r = pl.private_first(a, shop)
assert [c["title"] for c in r] == ["P1", "S1", "P2", "S2", "P3"], r  # never crosses days
assert sorted(c["title"] for c in r) == sorted(c["title"] for c in a)

b = [card("S1", "2026-11-21", True), card("S2", "2026-11-21", True), card("P1", "2026-11-21"), card("P2", "2026-11-21")]
assert [c["title"] for c in pl.private_first(b, shop)] == ["P1", "P2", "S1", "S2"]  # stable

u = [{"title": "S", "shop": True}, {"title": "P"}]  # undated: untouched
assert [c["title"] for c in pl.private_first(u, shop)] == ["S", "P"]

assert pl.private_first([], shop) == []
bad = lambda c: 1 / 0
assert [c["title"] for c in pl.private_first(a, bad)] != [] and len(pl.private_first(a, bad)) == 5

ctx = {"new": a, "x": 5, "hot": None}
o = pl.apply_to_home(ctx)
assert o["x"] == 5 and o["hot"] is None and len(o["new"]) == 5

# real shop detector: Reverb Brand New is a shop
rs = {"title": "Lauten LA-320", "source_name": "Reverb", "description": "Brand New · x", "first_seen": "2026-11-21"}
pv = {"title": "Neumann U87 mint", "source_name": "FB Marketplace", "description": "", "first_seen": "2026-11-21"}
assert [c["title"] for c in pl.private_first([rs, pv])] == ["Neumann U87 mint", "Lauten LA-320"]
print("OK private_lane")
