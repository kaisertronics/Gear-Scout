"""Plain script: python3 tests/test_heavy_ship_473.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.heavy_ship import note


def L(title, desc="", src="Facebook Marketplace"):
    return {"title": title, "description": desc, "source_name": src}


# heavy + ships -> note
n = note(L("Universal Audio LA-2A tube compressor", "Will ship"))
assert n and "freight may add about $" in n, n
assert note(L("Neve 5316 console", "can ship freight"))
assert note(L("SSL console 4000", "ships freight"))
assert note(L("Yamaha NS-10 pair", "free shipping"))
assert note(L("Yamaha HS8 monitors", "will ship"))
assert note(L("Pultec EQP-1A", "will ship", "Craigslist"))
assert note(L("Crown XLS power amp", "plus shipping"))

# light gear -> none
assert note(L("Urei 1176 compressor", "will ship")) is None
assert note(L("Empirical Labs Distressor", "will ship")) is None

# not 'ships' -> none
assert note(L("Neve 5316 console", "local pickup only")) is None
assert note(L("Neve 5316 console", "")) is None
assert note(L("Neve console", "ships", "eBay")) is None

# never raises
assert note(None) is None
assert note({}) is None
assert note({"title": None, "description": None}) is None
print("ok")
