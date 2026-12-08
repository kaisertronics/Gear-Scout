"""Plain script: python3 tests/test_freight_quote.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.freight_quote import quote

q = quote("SSL 4000 G console 48 channel", "", 12000, 1200)
assert q and q["lbs"] == 500 and q["delivered"] == q["freight"] + 12000, q
assert "delivered" in q["text"] and "freight" in q["text"], q
assert quote("Mackie 24-channel desk", "", 800, 800)["lbs"] == 250
assert quote("Mackie 16 channel desk", "", 500, 800)["lbs"] == 100
near = quote("Soundcraft 24 channel", "", 900, 400)["freight"]
far = quote("Soundcraft 24 channel", "", 900, 2800)["freight"]
assert far > near, (near, far)

assert quote("SSL 4000 console", "", 5000, 250) is None
assert quote("SSL 4000 console", "", 5000, None) is None
assert quote("SSL 4000 console", "free shipping", 5000, 1000) is None
assert quote("SSL 4000 console", "", None, 1000) is None
assert quote("SSL 4000 console", "", 0, 1000) is None
assert quote(None, None, "x", "y") is None
print("ok")
