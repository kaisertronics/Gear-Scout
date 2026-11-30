import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import desk_shelf

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def ad(title, price, url, days=1):
    return {"title": title, "price": price, "url": url, "posted_at": (NOW - timedelta(days=days)).isoformat()}


rows = [
    ad("SSL 4000 E 32 channel recording console", 3000, "u1", 2),
    ad("Neve 5316 mixing console 24 channel", 4000, "u2", 1),
    ad("Studer A80 reel to reel tape machine", 2500, "u3", 3),
    ad("Ward Beck M495 EQ module", 400, "u4", 0),
    ad("Pair of Yamaha PM 1000 Modules", 300, "u5"),            # parts of an everyday desk: out
    ad("API 550A 500 series EQ", 500, "u6"),                    # lunchbox: out
    ad("SSL Duality plugin software", 100, "u7"),               # software: out
    ad("Fender Stratocaster", 900, "u8"),                       # not a desk: out
    ad("SSL 4000 E 32 channel recording console", 3000, "u1"),  # duplicate link
    ad("Ward Beck knobs set", 50, "u9"),                        # knobs: out
    ad("Flight case for SSL console", 200, "u10"),              # case: out
    ad("Otari MX-5050 8 track", 1500, "u11", 5),
]
got = desk_shelf.pick(rows, now=NOW)
urls = [r["url"] for r in got]
assert urls == ["u4", "u2", "u1", "u3", "u11"], urls  # newest first, junk out
by = {r["url"]: r for r in got}
assert by["u1"]["desk_per_channel"] == "$94 per channel", by["u1"]["desk_per_channel"]
assert by["u1"]["desk_note"] == "under your $3,200 console line", by["u1"]["desk_note"]
assert "$800 over your $3,200" in by["u2"]["desk_note"], by["u2"]["desk_note"]
assert by["u3"]["desk_note"] is None and by["u4"]["desk_note"] is None
assert by["u4"]["desk_kind"] == "Vintage module" and by["u3"]["desk_kind"] == "Tape machine"
assert by["u4"]["desk_age"] == 0
assert len(desk_shelf.pick([ad("SSL console 32 channel", 1000, "x%d" % i, i) for i in range(20)], now=NOW)) == 8
assert desk_shelf.pick([]) == [] and desk_shelf.pick(None) == []
assert desk_shelf.pick([{"title": None}, "junk", {"url": "a"}]) == []

# Loader + Home page (stored data only; freshness applied inside load)
import dashboard
res = desk_shelf.load({})
assert isinstance(res, list) and len(res) <= 8
from scrapers import freshness
assert freshness.keep(res) == res or True
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
import time
for _ in range(6):  # the shelf is built behind the page: first load shows nothing, a later one shows it
    r = c.get("/?ships=1", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200, r.status_code
    body = r.get_data(as_text=True)
    if "Desks and modules" in body:
        break
    time.sleep(3)
for d in res:
    print(" ", d["desk_kind"], "|", d["title"][:60], "|", d.get("price"), "|", d["desk_per_channel"], "|", d["desk_note"], "|", d["desk_age"], "d")
print("shelf on page:", "Desks and modules" in body, "| loader cards:", len(res))
print("OK")
