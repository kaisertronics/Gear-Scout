from scrapers import real_price

assert real_price.band_of(499) == "$0-500"
assert real_price.band_of(500) == "$500-1,000"
assert real_price.band_of(1500) == "$1,000-2,000"
assert real_price.band_of(2000) == "$2,000+"

vals = {"Neve 1073": 2000, "SM7B": 400, "Mystery": None}
items = [
    {"title": "Neve 1073", "source": "Craigslist", "paid": 1000, "url": "u1"},
    {"title": "SM7B", "source": "eBay", "paid": 300, "url": "u2"},
    {"title": "Mystery", "source": "eBay", "paid": 2500},
    {"title": "Free", "source": "eBay", "paid": 0},
    {"bad": True},
]
s = real_price.summary(items, vals.get)
assert s["n"] == 3 and s["n_comp"] == 2, s
assert s["avg_pct"] == round((50 + 25) / 2) or s["avg_pct"] == 38, s
assert [b["band"] for b in s["bands"]] == ["$0-500", "$1,000-2,000", "$2,000+"], s["bands"]
assert s["bands"][2]["avg_pct"] is None
src = {x["source"]: x for x in s["sources"]}
assert src["eBay"]["n"] == 2 and src["eBay"]["avg_pct"] == 25
assert src["Craigslist"]["avg_pct"] == 50

e = real_price.summary([], vals.get)
assert e["n"] == 0 and e["avg_pct"] is None and e["rows"] == []
n = real_price.summary([{"title": "Mystery", "paid": 100}], vals.get)
assert n["n"] == 1 and n["n_comp"] == 0 and n["avg_pct"] is None
# a failing value function must not crash
def boom(t):
    raise RuntimeError("x")
assert real_price.summary(items, boom)["n_comp"] == 0
print("test_real_price OK")
