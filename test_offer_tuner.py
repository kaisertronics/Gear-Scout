import json
import os
import tempfile

_d = tempfile.mkdtemp(dir="/tmp")
os.environ["OFFER_LOG_PATH"] = os.path.join(_d, "offers.json")

from scrapers import offer_log
from scrapers.deal_checks import offer


def write(items):
    with open(os.environ["OFFER_LOG_PATH"], "w") as f:
        json.dump(items, f)
    os.utime(os.environ["OFFER_LOG_PATH"], None)
    offer_log._cache["mtime"] = None


def mk(i, reply, offered, source="Craigslist"):
    return {"id": f"x{i}", "at": "2026-01-01T00:00:00+00:00", "source": source, "seller": "s",
            "asking": 1000, "offered": offered, "reply": reply, "counter": None}


R = {"source": "Craigslist", "title": "Neve 1073 preamp", "previous_price": 1200}

# no file at all
assert offer_log.tuned_pct("Craigslist") is None
base = offer(R, 1000, None)
assert base["amount"] == 850, base

# fewer than 5 outcomes (no_reply doesn't count)
write([mk(1, "accepted", 800), mk(2, "accepted", 800), mk(3, "declined", 900),
       mk(4, "no_reply", 900), mk(5, "no_reply", 900)])
assert offer_log.tuned_pct("Craigslist") is None
assert offer(R, 1000, None)["amount"] == 850

# 5 outcomes but only 1 accepted
write([mk(1, "accepted", 800)] + [mk(i, "declined", 900) for i in range(2, 6)])
assert offer_log.tuned_pct("Craigslist") is None

# enough: 2 accepted at 20% under
write([mk(1, "accepted", 800), mk(2, "accepted", 800)] + [mk(i, "declined", 900) for i in range(3, 6)])
assert offer_log.tuned_pct("Craigslist") == 20.0
assert offer_log.tuned_pct("eBay") == 20.0  # falls back to all sources
o = offer(R, 1000, None)
assert o["amount"] == 800 and "worked averaged 20% under asking" in o["why"], o

# clamp high: 50% under -> 30%, tuned 700 (== 70% floor, allowed)
write([mk(1, "accepted", 500), mk(2, "accepted", 500)] + [mk(i, "declined", 900) for i in range(3, 6)])
assert offer_log.tuned_pct("Craigslist") == 30.0
assert offer(R, 1000, None)["amount"] == 700

# shallow average never raises the offer
write([mk(1, "accepted", 980), mk(2, "accepted", 980)] + [mk(i, "declined", 900) for i in range(3, 6)])
assert offer_log.tuned_pct("Craigslist") == 5.0
assert offer(R, 1000, None)["amount"] == 850

print("ok")
