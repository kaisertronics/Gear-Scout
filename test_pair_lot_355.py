from scrapers import home_pair_lot_check as h

rows = [
    {"title": "Neumann U87 matched pair", "price": "$5,000", "source_name": "Reverb"},
    {"title": "Genelec 8040 Stereo Pair", "price": "$1,200", "source_name": "Craigslist"},
    {"title": "Lot of 3 API 500 modules", "price": "$900", "source_name": "eBay"},
    {"title": "SM57 x2", "price": "$100", "source_name": "Facebook"},
    {"title": "SM57 2x", "price": "$100", "source_name": "Facebook"},
    {"title": "Yamaha HS8 (2)", "price": "$400", "source_name": "Facebook"},
    {"title": "Rode NT5 set of 2", "price": "$300", "source_name": "Reverb"},
    {"title": "Neve 1073 preamp", "price": "$2,000", "source_name": "Reverb"},
    {"title": "Pairing cable", "price": "$5", "source_name": "x"},
    {"title": "Slot machine", "price": "$5", "source_name": "x"},
    {"title": "Neumann U87 matched pair", "price": "$5,000", "source_name": "Reverb"},
    {"title": None}, 5, "",
]
r = h.find(rows)
titles = [x["title"] for x in r]
assert len(r) == 7, titles
assert "Neve 1073 preamp" not in titles and "Pairing cable" not in titles and "Slot machine" not in titles
assert r[0] == {"title": "Neumann U87 matched pair", "price": "$5,000", "source": "Reverb"}
assert len(h.find([{"title": "pair %d" % i} for i in range(50)])) == 30
assert h.find([]) == [] and h.find(None) == []
print("PASS")
