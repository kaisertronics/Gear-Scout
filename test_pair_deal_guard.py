"""Pair/set ads near market in total are not Best deals; single items unaffected.
Run in the container: docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/test_pair_deal_guard.py"""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import pair_guard as G
from scrapers.enrich import price_basis
import time
from scrapers import market_value as _mv
# no live pair index here: this test checks the plain used-value path
_mv._cache.update(at=time.time(), idx={}, pairs={})

PAIR = "Avantone Pro CLA-10A Active Studio Monitor Pair 2019 - Present - Black"
USED = 850


def deal_row(title, price, used, ship=50):
    return {"title": title, "price": price, "shipping": ship, "deal": {"used": used, "pct": 50, "delivered": 425}}


basis, qty, unit = price_basis(PAIR, None, 800)
print("basis", basis, qty, unit)
assert qty == 2 and basis == "set"

# the Avantone pair: $800 + $50 ship = $850 vs ~$850 used -> 0% under -> dropped
assert G.total_under_pct(PAIR, "$800", 50, USED) == 0
assert G.near_market(PAIR, "$800", 50, USED)
assert G.drop_near_market([deal_row(PAIR, "$800", USED)]) == []

# a pair that is really cheap in total (40% under) stays
assert not G.near_market(PAIR, "$500", 0, USED)
assert len(G.drop_near_market([deal_row(PAIR, "$500", USED, 0)])) == 1

# a single item with the same 50% under stays a deal
single = "Avantone Pro CLA-10A Active Studio Monitor Black"
assert G.total_under_pct(single, "$425", 50, USED) is None
assert not G.near_market(single, "$425", 50, USED)
assert len(G.drop_near_market([deal_row(single, "$425", USED)])) == 1

# a price stated "each" is not a set ad: untouched
each = "Avantone CLA-10A pair $425 each"
assert not G.near_market(each, "$425", 0, USED)

print("test_pair_deal_guard: all passed")
