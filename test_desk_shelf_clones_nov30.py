"""Clones, new Rupert Neve Designs gear and multi-channel racks are not 'vintage modules' (Nov 30 code review)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import desk_shelf

kind = desk_shelf.kind
assert kind({"title": "Sound Skulptor MP573 NEVE STYLE MIC PRE", "price": "$450"}) is None
assert kind({"title": "Rupert Neve Designs 5211 Studio Preamp", "price": "$1,750"}) is None
assert kind({"title": "Neve 3114 preamp 8 Channel rack 70s", "price": "$32,500"}) is None
assert kind({"title": "Neve 1073 mic preamp module", "price": "$1,800"}) == "module"
assert kind({"title": "Ward Beck M495 EQ module", "price": "$400"}) == "module"
print("OK")
