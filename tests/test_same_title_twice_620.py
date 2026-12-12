"""Plain script: python3 tests/test_same_title_twice_620.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.reposts import drop_dupes_final as f

T = "AudioScape Engineering Co. 76D Limiting Amplifier / Compressor 2021 - Black"


def ad(n, seller="G Sharp Music", price="$849", title=T, site="reverb.com/item"):
    return {"url": "https://%s/%d" % (site, n), "title": title, "price": price, "seller": seller}


# same seller, same title, price within 3% (re-list): one card, in the first strip
ctx = f({"new": [ad(1, price="$849")], "hot": [ad(2, price="$860")]})
assert len(ctx["new"]) == 1 and ctx["hot"] == [], ctx

# also inside a "+N more" stack
ctx = f({"new": [ad(1)], "local_stacks": [{"rows": [ad(2, price="$850"), ad(3, seller="Aces Roj", price="$900")]}]})
assert len(ctx["new"]) == 1
assert [r["seller"] for r in ctx["local_stacks"][0]["rows"]] == ["Aces Roj"], ctx

# the real Dec 12 pair: different sellers, different prices -> both stay
ctx = f({"new": [ad(1, seller="G Sharp Music", price="$849"), ad(2, seller="Aces Roj", price="$900")]})
assert len(ctx["new"]) == 2, ctx

# same seller but price more than 3% apart -> stays separate
ctx = f({"new": [ad(1, price="$849")], "hot": [ad(2, price="$900")]})
assert len(ctx["new"]) == 1 and len(ctx["hot"]) == 1, ctx

# different sellers, same price within 3% -> stay separate
ctx = f({"new": [ad(1, seller="A", price="$850")], "hot": [ad(2, seller="B", price="$855")]})
assert len(ctx["new"]) == 1 and len(ctx["hot"]) == 1, ctx

# no seller name -> never merged on this rule
ctx = f({"new": [ad(1, seller="", price="$850")], "hot": [ad(2, seller="", price="$855")]})
assert len(ctx["hot"]) == 1, ctx

# different site families -> stay separate
ctx = f({"new": [ad(1)], "hot": [ad(2, price="$860", site="www.ebay.com/itm")]})
assert len(ctx["hot"]) == 1, ctx

# exact same title + price still drops (old behaviour)
ctx = f({"new": [ad(1, seller="A")], "hot": [ad(2, seller="B")]})
assert ctx["hot"] == [], ctx
print("ok")
