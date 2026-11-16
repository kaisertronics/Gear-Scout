"""Plain checks for scrapers/lineage_ladder.py. Run: python test_lineage_ladder.py"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import lineage_ladder as L

vals = {"neumann:u87": 2400, "warm-audio:wa87": 450}
look = lambda k: vals.get(k)

r = L.ladder("warm-audio:wa87|x", look)
assert r and r["family"] == "U87"
assert [x["key"] for x in r["rows"] if x["current"]] == ["warm-audio:wa87"]
d = {x["key"]: x["value"] for x in r["rows"]}
assert d["neumann:u87"] == 2400 and d["united:ut87"] is None
assert L.ladder("rode:k2", look) is None and L.ladder("", look) is None and L.ladder(None, look) is None


def boom(k):
    raise RuntimeError("x")


assert all(x["value"] is None for x in L.ladder("akg:c12", boom)["rows"])
for fam, members in L.FAMILIES:
    assert 3 <= len(members) <= 6, fam
    assert len({k for k, _ in members}) == len(members)

try:
    from scrapers.enrich import model_key
    for t, k in [("Neumann U87 Ai", "neumann:u87ai"), ("Warm Audio WA-87", "warm-audio:wa87"),
                 ("United Studio Technologies UT87", "united:ut87"), ("AKG C12", "akg:c12"),
                 ("Advanced Audio CM12", "advanced:cm12"), ("Peluso 22 251", "peluso:251"),
                 ("Telefunken U67", "telefunken:u67")]:
        assert (model_key(t) or "").split("|")[0] == k, (t, model_key(t))
        assert L.ladder(k, look), k
except ImportError:
    pass
print("lineage ladder: all checks passed")
