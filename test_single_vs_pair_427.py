"""A single studio monitor is compared with half the pair value, with a plain note.
Run in the container: docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/test_single_vs_pair_427.py"""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import market_value
from scrapers.pair_guard import single_compare

market_value.pair_value = lambda t: (None, 0)

# $150 single vs $500 value: half = $250 -> 40% under (was 70% off the full figure)
r = single_compare("Yamaha NS-10M (single)", "", "$150", 500)
assert r and r["pct"] == 40 and r["half"] == 250, r
assert "priced for one" in r["note"] and "$250" in r["note"], r

# typical pair price known: half of that is used
market_value.pair_value = lambda t: (600, 5)
r = single_compare("Yamaha NS-10M one speaker", None, 150, 500)
assert r and r["half"] == 300 and r["pct"] == 50, r
market_value.pair_value = lambda t: (None, 0)

# pairs, plain ads, non-monitors, missing values: untouched
assert single_compare("Yamaha NS-10M pair", "", 300, 500) is None
assert single_compare("Yamaha NS-10M monitors", "", 300, 500) is None
assert single_compare("Neumann U87 (single)", "", 300, 500) is None
assert single_compare("Yamaha NS-10M (single)", "", None, 500) is None
assert single_compare("Yamaha NS-10M (single)", "", 150, None) is None
print("ok")
