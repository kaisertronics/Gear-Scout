import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.odd_gear import drop_odd_gear, wanted_by_main_gear


def names(l):
    return bool(l.get("wanted"))


def titles(items):
    return [i["title"] for i in drop_odd_gear(items, names)]


bad = {"title": "SSL UF1 + UF8 + UC1 Control Surface Bundle", "wanted": ["ssl"]}
good1 = {"title": "SSL Alpha VHD Pre 500 series preamp", "wanted": ["ssl"]}
good2 = {"title": "SSL XLogic Superanalogue preamp", "wanted": ["ssl"]}
explicit = {"title": "SSL UF8 controller", "wanted": ["uf8"]}

out = titles([bad, good1, good2, explicit])
assert bad["title"] not in out, out
assert good1["title"] in out and good2["title"] in out, out
assert explicit["title"] in out, out
print("OK")
