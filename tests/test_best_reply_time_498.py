import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers.best_reply_time import best_reply_time

UTC = timezone.utc


def entry(hour, delay_h, replied=True):
    at = datetime(2026, 12, 1, hour, 0, tzinfo=UTC)
    return {"at": at.isoformat(),
            "replied_at": (at + timedelta(hours=delay_h)).isoformat() if replied else None}


# too few replies -> nothing
assert best_reply_time([entry(18, 1)] * 7, tz=UTC) is None
# no-reply and old entries without timing do not count
assert best_reply_time([entry(18, 1)] * 7 + [entry(18, 1, False), {"at": "x"}], tz=UTC) is None
# 8 replies: evening ones fast, morning ones slow
items = [entry(18, 0.5), entry(19, 1), entry(20, 0.7), entry(18, 0.6),
         entry(9, 20), entry(10, 15), entry(9, 22), entry(10, 18)]
r = best_reply_time(items, tz=UTC)
assert r and r["n"] == 8 and r["label"] in ("6-9 PM", "5-8 PM", "7-10 PM"), r
# absurd delays are ignored
assert best_reply_time([entry(18, 1)] * 7 + [entry(18, 999)], tz=UTC) is None
# garbage input is safe
assert best_reply_time(None) is None
assert best_reply_time([None, 5, {}]) is None
print("ok")
