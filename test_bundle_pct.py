from scrapers import wishlist_drift, market_value
from scrapers.enrich import is_bundle

B = "SSL UF1 + UF8 + UC1 Complete Control Surface Bundle"
assert is_bundle(B), "SSL title should be a bundle"

rows = wishlist_drift.drift([{"title": B, "url": "u1", "price": "$2,400"}])
assert len(rows) == 1
r = rows[0]
assert r["label"] == "Bundle: check parts" and r["pct"] is None and r["drop"] is False, r
assert "over used value" not in r["label"]

# Single unit still shows a percent (mock the value lookup so it is stable).
single = "Shure SM7B Dynamic Microphone"
assert not is_bundle(single)
market_value.value = lambda t, d=None: (400, None)
market_value.value_support = lambda t: {}
market_value.skip_listing = lambda t: False
rows = wishlist_drift.drift([
    {"title": B, "url": "u1", "price": "$2,400"},
    {"title": single, "url": "u2", "price": "$200"},
    {"title": single + " B", "url": "u3", "price": "$900"},
    {"title": single + " C", "url": "u4", "price": "$390"},
])
by = {x["url"]: x for x in rows}
assert by["u2"]["pct"] == 50 and by["u2"]["label"] == "Now a bargain"
assert by["u3"]["drop"] is True and "over used value" in by["u3"]["label"]
order = [x["url"] for x in rows]
assert order == ["u2", "u4", "u1", "u3"], order  # bargain, fair, bundle, overpriced

from scrapers.shipping_check import check, label
assert label(check(2400, 150, None)) == "Ships $150: real price $2,550"
assert "%" in label(check(200, 50, 400))
print("ok")
