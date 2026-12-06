"""Plain script: python3 tests/test_freight_offer_524.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.heavy_ship import note, freight_usd, adjust_offer


def L(title, desc="", src="Facebook Marketplace"):
    return {"title": title, "description": desc, "source_name": src}


OFF = {"amount": 1000, "why": "a fair opening offer", "msg": "Hi! I can pay $1,000 and pick up.", "walk": 1200}

# heavy ships: freight known, note unchanged
a = L("Universal Audio LA-2A tube compressor", "Will ship")
assert freight_usd(a) == 80, freight_usd(a)
assert "freight may add about $80" in note(a)
o = adjust_offer(OFF, a)
assert o["amount"] == 920, o
assert "$80 rough freight" in o["freight_line"] and "$1,000" in o["freight_line"], o
assert "$920" in o["msg"] and OFF["amount"] == 1000  # original not mutated

# floor: never below 50% of the original
c = L("Neve 5316 console", "can ship freight")
assert freight_usd(c) == 400
small = adjust_offer({"amount": 600, "msg": "x $600"}, c)
assert small["amount"] == 300, small

# no freight -> unchanged
assert adjust_offer(OFF, L("Urei 1176", "will ship")) is OFF
assert adjust_offer(OFF, L("Neve 5316 console", "local pickup only")) is OFF
assert freight_usd(L("Neve 5316 console", "")) == 0
assert adjust_offer(None, a) is None
assert adjust_offer({}, a) == {}
assert adjust_offer(OFF, None) is OFF
print("ok")
