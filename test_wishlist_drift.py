from scrapers import market_value, wishlist_drift

VALUES = {"Bargain Pre": 1000.0, "Fair Pre": 1000.0, "Over Pre": 1000.0, "Thin Pre": 1000.0, "Sold Pre": 1000.0}
market_value.value = lambda t, d=None: (VALUES.get(t), 5)
market_value.value_support = lambda t: {"n": 2, "sold_n": 0, "thin": t == "Thin Pre"}
market_value.skip_listing = lambda t: False


def L(title, price, **kw):
    d = {"title": title, "url": "http://x/" + title.replace(" ", ""), "price": price}
    d.update(kw)
    return d


rows = wishlist_drift.drift([
    L("Over Pre", "$1,300"),
    L("Fair Pre", "$900"),
    L("Bargain Pre", "$400"),
    L("Thin Pre", "$400"),
    L("Unknown Pre", "$400"),
    L("Sold Pre", "$400", sold=True),
    L("Bargain Pre", "$400", pending=True),
    L("Fair Pre", "call me"),
])
assert [r["title"] for r in rows] == ["Bargain Pre", "Fair Pre", "Over Pre"], rows
b, f, o = rows
assert b["pct"] == 60 and b["label"] == "Now a bargain" and not b["drop"] and b["used"] == 1000
assert f["pct"] == 10 and f["label"] == "Fair price" and not f["drop"]
assert o["pct"] == -30 and o["drop"] and o["label"] == "Overpriced now (30% over used value)"
assert wishlist_drift.drift(None) == []
assert wishlist_drift.drift([None, 5]) == []
print("ok")
