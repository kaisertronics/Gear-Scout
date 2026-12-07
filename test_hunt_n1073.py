"""Hunt page: Neve 1073 / 1073-style preamp lane. Run inside the dashboard container."""
import os
import re
import sys
if os.path.isdir("/app") and "/app" not in sys.path:
    sys.path.append("/app")  # after the script's own folder, so a /tmp/gs overlay wins
import dashboard
from scrapers import hunt_board as HB

YES = ["Neve 1073 preamp", "Neve 1073LB", "Neve 1073 DPA", "AMS Neve 1073 DPD", "Neve Heritage 1073",
       "Neve Heritage preamp", "Golden Age Pre-73 MKIII", "Golden Age Project Pre 73", "Warm Audio WA73-EQ",
       "Warm Audio WA-73", "Warm Audio WA73", "1073 style preamp", "1073 clone mic pre", "AMS Neve 1073 single channel"]
NO = ["Neve 1073 flight case", "Neve 1073 cable", "Neve 1073 knob set", "Neve 1073 for parts",
      "Neve 1073 manual", "UAD Neve 1073 plugin", "Neve 1073 emulation software", "WTB Neve 1073",
      "Wanted: Neve 1073", "Neve 1073 power supply", "Neve 1073 rack ears", "Neve 1073 front panel",
      "Neve 5088 console", "Neve 8068", "AMS Neve 8078 console", "Neve 1073 broken", "Neumann U87",
      "Golden Age Project compressor", "Warm Audio WA-76"]
for t in YES:
    assert HB.kind_of(t) == "n1073", (t, HB.kind_of(t), HB.__file__)
for t in NO:
    assert HB.kind_of(t) != "n1073", t
# an SSL / Neve console still goes to the console lane
assert HB.kind_of("Neve 5088 console") == "console", HB.kind_of("Neve 5088 console")
assert HB.kind_of("Sony C-37A mic") == "sonyc"

rows = [
    {"title": "Neve 1073 preamp", "price": "$1,800", "url": "http://x/1", "description": ""},
    {"title": "Warm Audio WA73-EQ", "price": "$450", "url": "http://x/2", "description": ""},
    {"title": "Neve 1073 flight case", "price": "$300", "url": "http://x/3", "description": ""},
    {"title": "Neve 1073 preamp", "price": "$1,800", "url": "http://x/4", "description": ""},  # duplicate
    {"title": "Golden Age Pre-73", "price": "$80", "url": "http://x/5", "description": ""},  # under MIN_PRICE
]
out = HB.select(rows, junk_fn=lambda r: False)["n1073"]
assert [c["hunt"]["price"] for c in out] == [450, 1800], out
assert all(c["hunt"]["limit"] is None and c["hunt"]["in_budget"] is None for c in out)
assert HB.last_seen_days(["n1073"]).keys() == {"n1073"}

with dashboard.app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/hunt", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200, r.status_code
    html = r.get_data(as_text=True)
    assert "Neve 1073 and 1073-style preamps" in html
    print("n1073 header:", re.findall(r"Neve 1073 and 1073-style[^<]*<span[^>]*>[^<]*", html))
print("OK")
