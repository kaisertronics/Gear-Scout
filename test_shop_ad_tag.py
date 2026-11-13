from scrapers.shop_ad_tag import looks_like_shop_ad as f

assert f("Universal Audio Apollo Solo - November Sale")
assert f("Black Friday: Neumann TLM 103")
assert f("Cyber Monday deal Focusrite Clarett")
assert not f("selling my Apollo Solo")
assert not f("Neumann U87 for sale")
assert not f("Neumann U87 for sale by owner")
assert not f("Apollo Solo on sale, my last one, obo")
assert not f("Apollo Solo sale local pickup")
assert not f("")
assert not f(None)
assert not f("Wholesale Apollo")
print("shop_ad_tag OK")
