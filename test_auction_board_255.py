from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from scrapers import auction_board as AB

NOW = datetime(2026, 11, 24, 12, 0, tzinfo=ZoneInfo("America/Los_Angeles"))


def row(title, hours, url, bids=3, price=500):
    end = (NOW + timedelta(hours=hours)).astimezone(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d %H:%M")
    return {"title": title, "url": url, "price": price,
            "description": f"Auction · current bid ({bids} bids) · ends {end}"}


rows = [
    row("Universal Audio 1176 LN", 5, "a"),
    row("Neve 1073 preamp", 2, "b"),
    row("Neve 1073 preamp dupe", 2, "b"),
    row("Neumann U87 mic", 30, "c"),      # too far out
    row("Neumann U87 mic", -1, "d"),      # already ended
    row("Random toaster", 3, "e"),        # not on buy list
]
out = AB.pick(rows, NOW, lambda t: 1000 if "1073" in t else None)
assert [r["url"] for r in out] == ["b", "a"], out
assert out[0]["max_bid"] == 700 and out[1]["max_bid"] is None
assert out[0]["bids"] == 3 and out[0]["time_left"] == "2h 00m"
assert AB.pick(rows, NOW)[0]["max_bid"] is None
print("pick OK")

import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/auction-board", headers={"X-GearScout-Test": "1"})
print("/auction-board", r.status_code)
assert r.status_code == 200
print("ALL OK")
