"""Item 404: pair ads compare the whole price with 2 x the single used value."""
from scrapers.pair_guard import pair_compare
from scrapers import market_value

market_value.pair_value = lambda title: (None, 0)  # no pair comps: use 2 x single

r = pair_compare("Roswell Mini K47 matched pair", "", 850, "$380")
assert r, r
assert r["note"] == "pair: compared to 2 x $380", r
assert r["pct"] == -12, r  # 850 vs 760

r = pair_compare("Roswell Mini K47 matched pair", "", "$570", "$380")
assert r and r["pct"] == 25, r  # 570 vs 760

# 3+ pair comps: use the typical pair price
market_value.pair_value = lambda title: (700, 4)
r = pair_compare("Roswell Mini K47 matched pair", "", 560, "$380")
assert r and r["pct"] == 20 and "typical pair price $700" in r["note"], r
market_value.pair_value = lambda title: (None, 0)

# single mic: untouched
assert pair_compare("Roswell Mini K47 condenser mic", "", 400, "$380") is None
# priced each: untouched
assert pair_compare("Roswell Mini K47 pair, $400 each", "", 400, "$380") is None
# garbage in: never raises
assert pair_compare(None, None, None, None) is None
print("test_pair_label_404: all ok")
