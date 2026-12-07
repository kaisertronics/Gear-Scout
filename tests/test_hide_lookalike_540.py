"""Plain script: python3 tests/test_hide_lookalike_540.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import hide_lookalike as H

rows = [
    ("Behringer X32 Digital Mixer Mint", 1, 0, "Reverb"),
    ("Behringer X32 Digital Mixer Used", 1, 0, "eBay"),
    ("Behringer X32 Digital Mixer Great", 1, 0, "Reverb"),
    ("Neve 1073 Preamp Rack", 1, 0, "Reverb"),
    ("Neve 1073 Preamp Rack Unit", 0, 1, "Reverb"),
    ("Behringer X32 Digital Mixer Craigslist", 1, 0, "Craigslist"),
]
data = H.compute(rows)
assert len(data[0]) == 4 and len(data[1]) == 1, data

card = {"title": "Behringer X32 Digital Mixer", "source_name": "Reverb"}
assert H.is_lookalike(card, data)
assert H.is_lookalike(dict(card, source_name="eBay"), data)
assert not H.is_lookalike(dict(card, source_name="Facebook Marketplace"), data)
assert not H.is_lookalike(dict(card, favorite=True), data)
assert not H.is_lookalike({"title": "Neve 1073 Preamp Rack", "source_name": "Reverb"}, data)
assert not H.is_lookalike({"title": "Yamaha NS10 Monitors", "source_name": "Reverb"}, data)
assert not H.is_lookalike({"title": "", "source_name": "Reverb"}, data)

# Only 2 close hidden ads (word sets are de-duplicated, so use distinct ones): not enough
two = H.compute([("Behringer X32 Digital Mixer", 1, 0, "Reverb"),
                 ("Behringer X32 Digital Mixer Rack", 1, 0, "Reverb")])
assert not H.is_lookalike(card, two)
assert not H.is_lookalike(card, ((), ()))

# 3 distinct close hidden ads, none starred -> dim
three = H.compute([("Behringer X32 Digital Mixer", 1, 0, "Reverb"),
                   ("Behringer X32 Digital Mixer Rack", 1, 0, "Reverb"),
                   ("Behringer X32 Digital Mixer Used", 1, 0, "eBay"),
                   ("Behringer X32 Digital Mixer Case", 1, 0, "eBay")])
assert H.is_lookalike(card, three)
print("ok")
