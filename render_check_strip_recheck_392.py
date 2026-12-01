from scrapers.strip_recheck import keep, filter_strip

rednet = {"price": "$2,400", "price_ctx": {"typical": "$1,900", "qty": 1, "unit_value": 2400}}
c12 = {"price": "$6,670", "price_ctx": {}}
good = {"price": "$1,000", "price_ctx": {"typical": "$1,500", "qty": 1, "unit_value": 1000}}
ship = {"price": "$1,400", "shipping": 150, "price_ctx": {"typical": "$1,500", "qty": 1, "unit_value": 1400}}
pair = {"price": "$1,600", "price_ctx": {"typical": "$1,000", "qty": 2, "unit_value": 800}}
lane = {"price": "$900", "lane": {"value": 1200}}
assert not keep(rednet)
assert not keep(c12)
assert keep(good)
assert not keep(ship)
assert keep(pair)
assert keep(lane)
assert not keep(None)
assert filter_strip([rednet, c12, good]) == [good]
print("ok")
