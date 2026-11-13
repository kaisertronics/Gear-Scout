"""Checks scrapers.drive_or_ship with fake rows (no database needed)."""
from scrapers import drive_or_ship as d

assert d.gas_cost(30) == 12.0
assert d.gas_cost(None) is None
assert d.gas_cost(-1) is None
assert d.shipped_site("Reverb") == "Reverb"
assert d.shipped_site("eBay US") == "eBay"
assert d.shipped_site("Craigslist Seattle") == ""

rows = [(900, 40, "Reverb"), (850, 40, "Reverb"), (800, None, "eBay"), (700, 10, "Craigslist"), (0, 5, "eBay")]
best = d.cheapest_shipped(rows)
assert best["total"] == 890 and best["site"] == "Reverb", best
assert d.cheapest_shipped([]) is None
assert d.cheapest_shipped([(500, None, "eBay")]) is None

assert d.format_line(30, best) == "Drive ~$12 gas round trip · or shipped: $850 + $40 on Reverb"
assert d.format_line(30, None) == "Drive ~$12 gas round trip"
assert d.format_line(None, best) == ""
free = {"price": 600, "ship": 0, "total": 600, "site": "eBay"}
assert d.format_line(10, free) == "Drive ~$4 gas round trip · or shipped: $600 with free shipping on eBay"

# Whole-line check with a fake index (model_key needs the app's enrich module)
from scrapers.enrich import model_key
title = "Shure SM7B dynamic microphone"
k = model_key(title)
if k:
    line = d.drive_or_ship({"title": title, "source_name": "Craigslist Seattle", "distance": 30}, {k: best})
    assert line == "Drive ~$12 gas round trip · or shipped: $850 + $40 on Reverb", line
    assert d.drive_or_ship({"title": title, "source_name": "Reverb", "distance": 30}, {k: best}) == ""
    assert d.drive_or_ship({"title": title, "source_name": "Craigslist Seattle"}, {k: best}) == ""
    assert d.drive_or_ship({"title": title, "source_name": "Craigslist Seattle", "distance": 30}, {}) == "Drive ~$12 gas round trip"
assert d.drive_or_ship(None) == ""
print("ok")
