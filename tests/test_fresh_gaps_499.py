import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from scrapers import fresh_gaps  # noqa: E402
from scrapers.peak_hours import TZ  # noqa: E402

NOW = datetime(2026, 12, 5, 20, 0, tzinfo=timezone.utc)


def _utc(day_back, local_hour, minute=5):
    base = (NOW - timedelta(days=day_back)).astimezone(TZ).replace(
        hour=local_hour, minute=minute, second=0, microsecond=0)
    return base.astimezone(timezone.utc).isoformat()


def _data(quiet_hours, per_hour=4):
    ads, runs = [], []
    for d in range(1, 7):
        for h in range(24):
            runs.append(("Craigslist", _utc(d, h)))
            if h not in quiet_hours:
                for _ in range(per_hour):
                    ads.append(("Craigslist", _utc(d, h)))
    return ads, runs


def test_finds_gap():
    ads, runs = _data({3, 4})
    g = fresh_gaps.find_gaps(ads, runs, now=NOW)
    assert len(g) == 1, g
    assert g[0]["label"] == "3-5 AM" and g[0]["rate"] == 4, g
    assert g[0]["text"] == "Craigslist: nothing new 3-5 AM, usually 4 ads/hour", g[0]["text"]


def test_no_gap():
    ads, runs = _data(set())
    assert fresh_gaps.find_gaps(ads, runs, now=NOW) == []


def test_too_little_data():
    ads, runs = _data({3, 4}, per_hour=0)
    assert fresh_gaps.find_gaps(ads[:5], runs, now=NOW) == []
    ads, runs = _data({3, 4}, per_hour=1)
    ads = ads[:20]
    assert fresh_gaps.find_gaps(ads, runs, now=NOW) == []


def test_unchecked_hours_not_gaps():
    ads, runs = _data({3, 4})
    runs = [r for r in runs if fresh_gaps._parse(r[1]).astimezone(TZ).hour not in (3, 4)]
    assert fresh_gaps.find_gaps(ads, runs, now=NOW) == []


def test_wraps_midnight_and_caps_lines():
    ads, runs = _data({23, 0, 1})
    g = fresh_gaps.find_gaps(ads, runs, now=NOW)
    assert len(g) == 1 and g[0]["label"] == "11PM-2AM", g
    many_ads, many_runs = [], []
    for i in range(10):
        a, r = _data({3, 4})
        many_ads += [("Site%d" % i, x[1]) for x in a]
        many_runs += [("Site%d" % i, x[1]) for x in r]
    assert len(fresh_gaps.find_gaps(many_ads, many_runs, now=NOW)) == fresh_gaps.MAX_LINES


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("all passed")
