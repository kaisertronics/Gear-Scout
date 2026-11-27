from scrapers.ship_insurance import note, applies, NOTE

pos = [
    {"title": "Neve 1073", "price": "$1,200", "source_name": "eBay"},
    {"title": "Manley", "price": 900, "source_name": "Reverb"},
    {"title": "API 512c", "description": "will ship", "price": "$850", "source_name": "Craigslist"},
    {"title": "Apollo", "description": "can ship, plus shipping", "price": "$2,000.00", "source_name": "Facebook Marketplace"},
]
neg = [
    {"title": "Neve 1073", "price": "$799", "source_name": "eBay"},
    {"title": "Neve 1073", "price": "$1,200", "source_name": "eBay", "description": "Local pickup only"},
    {"title": "Manley", "price": "$1000", "source_name": "Reverb", "description": "no shipping"},
    {"title": "API 512c", "price": "$850", "source_name": "Craigslist"},
    {"title": "API 512c", "description": "no shipping", "price": "$850", "source_name": "Craigslist"},
    {"title": "x", "source_name": "eBay"},
    {"title": "x", "price": None, "source_name": "eBay"},
    {"title": "x", "price": True, "source_name": "eBay"},
    {"title": None, "description": 5, "price": "abc", "source_name": None},
    {},
]
for l in pos:
    assert applies(l) is True, l
    assert note(l) == NOTE, l
for l in neg:
    assert applies(l) is False, l
    assert note(l) is None, l
for bad in (None, "ships $900", 5, ["x"], 3.2):
    assert applies(bad) is False
    assert note(bad) is None
print("ok")
