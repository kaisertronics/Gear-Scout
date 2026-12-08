"""Plain script: python3 tests/test_auction_just_started_556.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.auction_note import just_started

NOW = 1_800_000_000


def auc(pct, secs=2 * 86400, **kw):
    return dict({"is_auction": True, "source_name": "eBay", "comp": {"pct": pct, "ref": "$900"},
                 "auction_left": {"ts": NOW + secs}}, **kw)


assert just_started(auc(99), now=NOW) is True       # $0.25 on a $900 mic
assert just_started(auc(90), now=NOW) is True       # exactly 10% of comp
assert just_started(auc(89), now=NOW) is False      # real bargain-looking bid, not tiny
assert just_started(auc(50), now=NOW) is False
assert just_started(auc(99, -60), now=NOW) is False  # already ended
assert just_started(auc(99, sold=True), now=NOW) is False
assert just_started(auc(99, is_auction=False), now=NOW) is False
assert just_started(auc(99, source_name="Craigslist"), now=NOW) is False
assert just_started({"is_auction": True, "source_name": "eBay"}, now=NOW) is False  # no comp
assert just_started({}, now=NOW) is False
assert just_started(None, now=NOW) is False
print("ok")
