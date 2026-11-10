from scrapers.odd_gear import drop_odd_gear
from scrapers.base import keyword_match  # noqa: F401  (import check only)

def mk(title, wanted=("ssl",), **kw):
    d = {"title": title, "wanted": list(wanted)}
    d.update(kw)
    return d

wanted_fn = lambda l: bool(l.get("wanted"))
hidden = [
    "Ibanez PS60-SSL Paul Stanley Signature Iceman with Pine Fretboard 2018 - 2019 - Silver Sparkle",
    "Fender American Stratocaster SSL sunburst",
    "Gibson Les Paul Standard",
    "Epiphone SSL electric guitar",
    "Fender Jazz bass guitar",
]
for t in hidden:
    assert drop_odd_gear([mk(t)], wanted=wanted_fn) == [], t
keep = [
    "SSL Alpha VHD preamp",
    "Neumann U87 Ai",
    "SSL XLogic channel strip",
    "Fender Rhodes Mark I",
    "Ibanez Tube Screamer TS9",
]
for t in keep:
    wanted = ("ssl",) if "SSL" in t else ("u87",) if "U87" in t else ()
    assert len(drop_odd_gear([mk(t, wanted)], wanted=wanted_fn)) == 1, t
# starred or a term naming the instrument keeps the guitar
g = hidden[0]
assert drop_odd_gear([mk(g, favorite=True)], wanted=wanted_fn)
assert drop_odd_gear([mk(g, ("iceman",))], wanted=wanted_fn)
print("ok")
