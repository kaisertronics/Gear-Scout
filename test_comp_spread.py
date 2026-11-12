"""Checks fair_range_wide(): flags models whose fair range top is over 2.5x the bottom."""
from scrapers import market_value as mv

mv.index = lambda *a, **k: {}      # don't rebuild the real index
mv._key = lambda t: (t or "").lower() or None  # simple key: the title itself


def setup(samples):
    mv._cache["samples"] = {"sold": {}, "asks": samples}


setup({"wide": [100, 120, 300, 400, 900], "narrow": [900, 1000, 1100, 1200, 1300], "few": [100, 900]})
assert mv.fair_range_wide("wide") is True
assert mv.fair_range_wide("narrow") is False
assert mv.fair_range_wide("few") is False
assert mv.fair_range_wide("unknown") is False
assert mv.fair_range_wide("") is False
# fair_range output unchanged
assert mv.fair_range("narrow") == ("$1,000–$1,200", 5)
assert mv.fair_range("few") is None
# exactly 2.5x is not wide
setup({"edge": [100, 100, 250, 250, 250]})
assert mv.fair_range_wide("edge") is False
print("ok")
