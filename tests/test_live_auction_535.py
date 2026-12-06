"""Plain script: python3 tests/test_live_auction_535.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.auction_note import still_bidding

NOW = 1_800_000_000


def auc(secs, **kw):
    return dict({"is_auction": True, "source": "ebay", "auction_left": {"ts": NOW + secs}}, **kw)


assert still_bidding(auc(5 * 3600), now=NOW) is True
assert still_bidding(auc(30 * 60), now=NOW) is False
assert still_bidding(auc(-600), now=NOW) is False
assert still_bidding(auc(5 * 3600, sold=True), now=NOW) is False
assert still_bidding({"is_auction": True, "source": "ebay"}, now=NOW) is True  # unknown end
assert still_bidding({"is_auction": False, "source": "ebay"}, now=NOW) is False
assert still_bidding({"source": "craigslist", "description": "Clean unit"}, now=NOW) is False
assert still_bidding({}, now=NOW) is False
assert still_bidding(None, now=NOW) is False
print("ok")
