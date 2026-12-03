import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import star_scoreboard as S

NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)


def iso(days_ago):
    return (NOW - timedelta(days=days_ago)).isoformat()


def live(src="Facebook — Seattle", url="u"):
    return {"url": url, "source_name": src, "first_seen": iso(2), "last_seen": iso(0), "sold": 0}


def sold(days, src="Facebook — Seattle", url="s"):
    return {"url": url, "source_name": src, "first_seen": iso(20), "sold": 1,
            "sold_at": (NOW - timedelta(days=20) + timedelta(days=days)).isoformat()}


# no data
assert S.line([], NOW) == ""
assert S.line(None, NOW) == ""
assert S.line([live(), live()], NOW) == ""
assert S.line([{"bad": 1}, 5, None], NOW) == ""

# sold counts, fewer than 3 samples -> no median
two = [sold(4), sold(8), live()]
t = S.line(two, NOW)
assert "Of your 3 saved ads, 2 have sold or vanished." == t, t

# one gone: singular
assert S.line([sold(3), live()], NOW).startswith("Of your 2 saved ads, 1 has sold or vanished.")

# medians
many = [sold(2), sold(6), sold(10), live(url="a"), live(url="b")]
t = S.line(many, NOW)
assert "3 have sold or vanished" in t and "about 6 days" in t, t
assert "Ads from Facebook usually sell within ~6 days, so decide early." in t, t

# per-site: Reverb has only 2 samples -> no site line for a Reverb-only live star
mix = [sold(2), sold(6), sold(10), sold(1, "Reverb — x"), sold(3, "Reverb — x"), live("Reverb — x")]
t = S.line(mix, NOW)
assert "Ads from" not in t, t

# site with most live stars wins
mix2 = many + [live("Facebook — x", "c")]
assert "Ads from Facebook" in S.line(mix2, NOW)

# sold without sold_at: counted but no median
nodate = [{"url": str(i), "source_name": "eBay — x", "first_seen": iso(9), "sold": 1} for i in range(4)]
t = S.line(nodate, NOW)
assert t == "Of your 4 saved ads, 4 have sold or vanished.", t

# vanished (not seen in 72h on a rescanned site) counts as gone
vanished = {"url": "v", "source_name": "Craigslist — x", "first_seen": iso(10), "last_seen": iso(8), "sold": 0}
assert "1 has sold or vanished" in S.line([vanished, live()], NOW)

print("ok")
