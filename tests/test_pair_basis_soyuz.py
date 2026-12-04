"""Plain script: python3 tests/test_pair_basis_soyuz.py
A "Stereo Pair" ad priced near one mic's typical price is the price of the PAIR,
not "likely each", so the % under badge can't contradict the delivered line."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import market_value
from scrapers.enrich import price_basis, price_context

T = "Soyuz Microphones 013 TUBE Small Diaphragm Cardioid Condenser Microphone Stereo Pair 2019 - Present"

# pair wording, no "each": the set price, split per mic, even next to a $2,900 typical
assert price_basis(T, "", 2400.0, 2900) == ("set", 2, 1200.0), price_basis(T, "", 2400.0, 2900)
assert price_basis("Matched pair Neumann KM184", "", 1500.0, 1600)[0] == "set"
# explicit "each" still wins; non-pair multi-piece ads keep the each? guess
assert price_basis("Pair of SM57 $100 each", "", 100.0, 100)[0] == "each"
assert price_basis("2x SM57", "", 100.0, 100)[0] == "each?"

ctx = price_context(T, "$2,400", {}, None)
assert ctx["basis"] == "set" and ctx["qty"] == 2 and ctx["unit_value"] == 1200.0, ctx

# per-piece used value of a pair ad is half the typical pair price (not the pooled median)
k = market_value._key(T)
assert k
market_value._cache.update(at=1e18, idx={k: (2900, 6)}, tiers={}, pairs={k: (2650, 7)}, sold={})
v, n = market_value.value(T)
assert v == 1325 and n == 7, (v, n)
assert market_value.value("Soyuz 013 TUBE Small Diaphragm Condenser Microphone")[0] == 2900
j = market_value.judge(T, 1200 + 98 / 2)
assert j["pct"] == 6, j
print("ok")
