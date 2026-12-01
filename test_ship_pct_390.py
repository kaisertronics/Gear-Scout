from scrapers.shipping_check import apply_delivered, delivered_pct


def card(price, ship, ref, ask_pct, uv=None, qty=1, deal=True):
    return {"price": f"${price:,}", "shipping": ship,
            "comp": {"pct": ask_pct, "ref": f"${ref:,}", "label": "Used market", "est": False},
            "price_ctx": {"unit_value": uv or price, "qty": qty, "pct_under": ask_pct, "deal": deal}}


# 1. NS-10M pair: $699 + $80 shipping, used value $800 -> 12% on the ad, ~3% delivered
l = card(699, 80, 800, 13)
assert apply_delivered(l) is True
assert l["comp"]["pct"] == 3 and l["comp"]["ask_pct"] == 13, l["comp"]
assert l["price_ctx"]["deal"] is True and l["price_ctx"]["pct_under"] < 13
# running it again changes nothing (cached cards get this on every page view)
before = (dict(l["comp"]), dict(l["price_ctx"]))
apply_delivered(l)
assert (l["comp"], l["price_ctx"]) == before

# 2. WA-251: $449 + $49 shipping, value $525 -> 14% on the ad, 5% delivered
l = card(449, 49, 525, 14)
apply_delivered(l)
assert l["comp"]["pct"] == 5, l["comp"]

# 3. Distressor: delivered is OVER used value, so no "% under" is left
l = card(1100, 130, 1185, 7)
l["comp"]["pct"] = 7
apply_delivered(l)
assert l["comp"]["pct"] < 0, l["comp"]
assert l["price_ctx"]["deal"] is False, l["price_ctx"]

# no shipping known, free shipping, sold or auction: unchanged
for ship in (None, 0):
    l = card(700, ship, 900, 22)
    assert apply_delivered(l) is False and l["comp"]["pct"] == 22
l = card(700, 90, 900, 22)
l["sold"] = True
assert apply_delivered(l) is False and l["comp"]["pct"] == 22
l = card(700, 90, 900, 22)
l["description"] = "Auction, ends 2026-12-01 10:00"
assert apply_delivered(l) is False and l["comp"]["pct"] == 22

# a pair ad: shipping is split per piece against the per-piece used value
l = card(1000, 100, 600, 17, uv=500, qty=2)
apply_delivered(l)
assert l["comp"]["pct"] == round(17 - 50 / 600 * 100), l["comp"]

assert delivered_pct(None, 50, 800) is None
assert delivered_pct(20, 0, 800) == 20
assert apply_delivered(None) is False
print("ok")
