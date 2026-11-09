from scrapers import dealer_ceiling as dc

s = dc.summarize([1000, 1400, 1200])
assert s == {"n": 3, "low": 1000, "mid": 1200, "high": 1400}, s
assert dc.summarize([1000]) is None
assert dc.summarize([]) is None
assert dc.summarize([0, -5, None, "x", 900]) is None

# never raises, returns None on bad input
assert dc.dealer_ask(None, {"Shop"}) is None
assert dc.dealer_ask({"title": "Neumann U87"}, set()) is None
assert dc.dealer_ask({"title": "Neumann U87", "source_name": "Shop"}, {"Shop"}) is None  # shop ads themselves

# seeded index: a private ad for a known model gets the line
from scrapers.enrich import model_key
title = "Neumann U87 Ai condenser microphone"
key = model_key(title)
if key:
    dc._cache.update(at=10**12, names=frozenset({"Shop"}), index={key: dc.summarize([3000, 3400])})
    r = dc.dealer_ask({"title": title, "source_name": "Craigslist"}, {"Shop"})
    assert r and r["text"] == "Dealers ask ~$3,200" and r["n"] == 2, r
    assert dc.dealer_ask({"title": "Totally unrelated thing", "source_name": "Craigslist"}, {"Shop"}) is None
print("dealer_ceiling tests passed")
