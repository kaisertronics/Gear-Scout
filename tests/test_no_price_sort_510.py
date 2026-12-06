import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers.no_price_sort import is_unpriced, unpriced_last

for p in (None, "", "  ", 0, "0", "$0", "$0.00", "Call", "call me", "ask", "TBD"):
    assert is_unpriced(p), p
for p in ("$450", "1,200", 85, "$0.99", "USD 300"):
    assert not is_unpriced(p), p

a = {"title": "a", "price": "$500"}
b = {"title": "b", "price": ""}
c = {"title": "c", "price": "$200"}
d = {"title": "d", "price": "call"}
e = {"title": "e", "price": None, "price_ask": "price not listed, ask"}
s = {"rows": [a], "price": None}
out = unpriced_last([b, a, d, c, e, s])
assert out == [a, c, e, s, b, d], out  # priced/masked/stack keep order, unpriced go last in order
assert unpriced_last([]) == [] and unpriced_last(None) == []
assert unpriced_last([a, c]) == [a, c]
print("ok")
