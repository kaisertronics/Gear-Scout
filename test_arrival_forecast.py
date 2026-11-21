import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers.arrival_forecast import forecast

now = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)


def day(n):
    return (now - timedelta(days=n)).isoformat()


# few ads -> None
assert forecast([(day(10), 500), (day(5), 600), (day(1), 700)], now) is None
# expensive ads and missing prices do not count
assert forecast([(day(10), 500), (day(8), 600), (day(6), 1500), (day(4), None), (day(2), 700)], now) is None
# regular spacing: every 4 days, newest 3 days ago
r = forecast([(day(15), 500), (day(11), 600), (day(7), 700), (day(3), 800)], now)
assert r and r["every_days"] == 4.0 and r["last_seen_days"] == 3 and r["n"] == 4, r
assert r["text"] == "usually every 4 days, last seen 3 days ago", r["text"]
# median ignores one odd gap
r = forecast([(day(30), 500), (day(28), 500), (day(26), 500), (day(5), 500), (day(3), 500)], now)
assert r["every_days"] == 2.0, r
# same-day newest ad
r = forecast([(day(3), 500), (day(2), 500), (day(1), 500), (day(0), 500)], now)
assert r["last_seen_days"] == 0 and r["text"] == "usually every 1 day, last seen today", r
print("all arrival_forecast tests passed")
