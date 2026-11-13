from scrapers.price_num import parse_price, price_range

assert parse_price("$1,200") == 1200.0
assert parse_price("1200.00 USD") == 1200.0
assert parse_price("$1,200 - $1,400") == 1200.0
assert parse_price(850) == 850.0
for bad in (None, "", "  ", "Free", "call me", "$0", object(), True):
    assert parse_price(bad) is None, bad
assert price_range([]) is None
assert price_range(None) is None
assert price_range(["Free", None]) is None
assert price_range(["$500", "$1,200 - $1,400", "x", "2000.50 USD"]) == (500.0, 2000.5, 3)
print("price_num OK")
