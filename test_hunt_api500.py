"""Hunt page: API / CAPI 500-series lane (build item 552). Run inside the dashboard container."""
import os
import re
import sys
if os.path.isdir("/app") and "/app" not in sys.path:
    sys.path.append("/app")  # after the script's own folder, so a /tmp/gs overlay wins
import dashboard
from scrapers import hunt_board as HB

YES = ["API 512c Mic Preamp 500 Series", "API 550A 3-band EQ", "API 550b 4-band EQ module",
       "API 560 graphic EQ 500 series", "CAPI VP28 preamp", "CAPI VP25 500 series", "CAPI 312 mic pre",
       "API 500 series lunchbox 6 slot", "API lunchbox", "Radial Workhorse 500 series chassis",
       "500 series rack 10 slot"]
NO = ["API 512c knob set", "API 500 series lunchbox case", "API 550A faceplate", "Cable for API 512c",
      "API 512c for parts", "API 550A style clone", "Neumann U87", "Sennheiser 550", "API 1608 console",
      "API 500 power supply", "Behringer 500 series chassis", "API 2500 compressor"]
for t in YES:
    assert HB.kind_of(t) == "api500", (t, HB.kind_of(t), HB.__file__)
for t in NO:
    assert HB.kind_of(t) != "api500", t

rows = [
    {"title": "API 512c preamp", "price": "$500", "url": "http://x/1", "description": ""},
    {"title": "API 550A EQ", "price": "$1,400", "url": "http://x/2", "description": ""},
    {"title": "API 512c knob", "price": "$300", "url": "http://x/3", "description": ""},
    {"title": "API 512c preamp", "price": "$500", "url": "http://x/4", "description": ""},  # duplicate
    {"title": "CAPI VP28 pair", "price": "$1,800", "url": "http://x/5", "description": ""},
]
out = HB.select(rows, junk_fn=lambda r: False)["api500"]
assert [c["hunt"]["price"] for c in out] == [500, 1400, 1800], out
assert out[0]["hunt"]["in_budget"] and not out[1]["hunt"]["in_budget"]
assert out[2]["hunt"]["pair"] and out[2]["hunt"]["in_budget"] and out[2]["hunt"]["limit"] == HB.API500_PAIR
assert HB.last_seen_days(["api500"]).keys() == {"api500"}

with dashboard.app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/hunt", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200, r.status_code
    html = r.get_data(as_text=True)
    assert "500-series modules and 500 chassis" in html
    print("api500 header:", re.findall(r"500-series modules[^<]*<span[^>]*>[^<]*", html))
    print("none-fresh lines:", re.findall(r"None fresh now\.[^<]*", html))
print("OK")
