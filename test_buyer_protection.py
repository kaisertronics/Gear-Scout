"""Checks scrapers.buyer_protection.buyer_protection for each source."""
from scrapers.buyer_protection import buyer_protection as bp

assert bp({"source_name": "Reverb"}) == "Reverb buyer protection"
assert bp({"source_name": "eBay"}) == "eBay money-back guarantee"
# Facebook shipped checkout (listed shipping amount, or checkout wording)
assert bp({"source_name": "Facebook Marketplace", "shipping": 25.0}) == "Facebook checkout protection"
assert bp({"source_name": "Facebook Marketplace", "shipping": 0}) == "Facebook checkout protection"
assert bp({"source_name": "Facebook Marketplace", "description": "Buy with checkout"}) == "Facebook checkout protection"
# Facebook / Craigslist local cash
assert bp({"source_name": "Facebook Marketplace", "title": "SM7B", "description": "pickup only"}) == "Cash local: no buyer protection"
assert bp({"source_name": "Facebook Marketplace", "title": "SM7B"}) == "Cash local: no buyer protection"
assert bp({"source_name": "Craigslist Seattle", "title": "Neve 1073"}) == "Cash local: no buyer protection"
assert bp({"source_name": "Craigslist Seattle", "shipping": 20}) == "Cash local: no buyer protection"
# Seller just says "will ship" (not checkout): say nothing
assert bp({"source_name": "Craigslist Seattle", "description": "will ship"}) == ""
assert bp({"source_name": "FB Marketplace — Mid-Atlantic", "title": "x"}) == "Cash local: no buyer protection"
assert bp({"source_name": "FB Marketplace — Mid-Atlantic", "shipping": 30}) == "Facebook checkout protection"
# Unknown / empty
assert bp({"source_name": "Sweetwater"}) == ""
assert bp({}) == ""
assert bp(None) == ""
print("ok")
