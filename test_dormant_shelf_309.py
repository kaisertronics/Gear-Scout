import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import dormant_shelf as D

key = lambda t: t.lower().split()[0]
val = lambda k: {"neve": 2000, "api": 1000}.get(k)


def row(title, price, src="ShopGoodwill", **kw):
    d = {"title": title, "url": "http://x/" + title + str(price), "price": price, "source_name": src}
    d.update(kw)
    return d


rows = [
    row("neve 1073", 1200),                                  # 40% under: kept
    row("neve cheap", 400),                                  # below band
    row("neve pricey", 2500),                                # above band
    row("neve ok", 1600),                                    # only 20% under
    row("neve sold", 1000, sold=1),
    row("neve hidden", 1000, hidden=1),
    row("neve pend", 1000, pending=1),
    row("neve zero", 0),
    row("neve ebay", 1000, src="eBay"),
    row("neve alto", 900, src="Alto Music — Used & B-Stock"),
    row("neve lm", 1100, src="Long & McQuade — Used Pro Audio"),
    row("neve altoona", 900, src="Craigslist — Altoona"),
    row("api 500", 700, src="ShopGoodwill"),                 # 30% under
    row("unknown thing", 600),                               # no value
]
out = D.shelf(rows, key, val)
titles = [o["title"] for o in out]
assert titles == ["neve alto", "neve lm", "neve 1073", "api 500"], titles
assert out[0]["pct_under"] == 55 and out[0]["source"] == "Alto Music"
assert D.shelf([], key, val) == []
many = [row("neve n%d" % i, 1000 + i) for i in range(20)]
assert len(D.shelf(many, key, val)) == 8
print("dormant shelf tests passed")
