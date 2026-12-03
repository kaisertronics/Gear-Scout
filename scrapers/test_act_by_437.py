import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import star_scoreboard as S

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def iso(days_ago):
    return (NOW - timedelta(days=days_ago)).isoformat()


def live(age=2, src="Facebook — Seattle"):
    return {"url": "u", "source_name": src, "first_seen": iso(age), "last_seen": iso(0), "sold": 0}


def sold(days, src="Facebook — Seattle"):
    return {"url": "s", "source_name": src, "first_seen": iso(20), "sold": 1,
            "sold_at": (NOW - timedelta(days=20) + timedelta(days=days)).isoformat()}


favs = [sold(2), sold(6), sold(10), sold(1, "Reverb — x"), sold(3, "Reverb — x")]
med = S.site_medians(favs, NOW)
assert med == {"Facebook": 6}, med  # Reverb has only 2 sales
assert S.site_medians([], NOW) == {} and S.site_medians(None, NOW) == {}

assert S.act_by_note(live(2), med, NOW) == "Ads from this site usually sell in ~6 days; yours is day 3.", S.act_by_note(live(2), med, NOW)
assert S.act_by_note(live(0), med, NOW).endswith("day 1.")
assert S.act_by_note(live(2, "Reverb — x"), med, NOW) == ""  # no median for the site
assert S.act_by_note(sold(2), med, NOW) == ""  # not live
assert S.act_by_note({"source_name": "Facebook — x", "last_seen": iso(0)}, med, NOW) == ""  # no date
assert S.act_by_note(live(2), {}, NOW) == ""
assert S.act_by_note(None, med, NOW) == ""
assert S.act_by_note(live(2), None, NOW) == ""
print("ok")
