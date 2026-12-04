"""Plain script: python3 tests/test_same_title_seller_479.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.reposts import collapse_same_title_seller as c


def ad(n, seller="Bob", title="Neve 1073 preamp pair", price="$1000", fs="2026-12-0%d", site="facebook.com/marketplace/item"):
    return {"url": "https://www.%s/%d" % (site, n), "title": title, "price": price,
            "seller": seller, "first_seen": fs % n if "%" in fs else fs}


# 3 different urls, different prices: folded to newest
rows = [ad(1, price="$900"), ad(3, price="$1100"), ad(2), ad(4, seller="Sue")]
out = c(rows)
assert len(out) == 2, out
assert out[0]["url"].endswith("/3") and out[0]["repost_count"] == 3
assert "repost_count" not in rows[1]  # input not mutated
assert out[1]["seller"] == "Sue"

# only 2 urls: untouched
two = [ad(1), ad(2)]
assert c(two) == two

# same url repeated 3 times is not 3 different urls
same = [ad(1), ad(1), ad(1)]
assert c(same) == same

# empty seller never grouped
nos = [ad(1, seller=""), ad(2, seller=""), ad(3, seller="")]
assert c(nos) == nos

# different site family not grouped together
mix = [ad(1), ad(2), ad(3, site="sfbay.craigslist.org/d")]
assert c(mix) == mix

# bad input returns unchanged
bad = [ad(1), None, 5]
assert c(bad) == bad
assert c(None) is None
print("ok")
