"""Hunt page: Sony C-56 / C-38 / C-37 mic lane. Run inside the dashboard container."""
import os
import re
import sys
if os.path.isdir("/app") and "/app" not in sys.path:
    sys.path.append("/app")  # after the script's own folder, so a /tmp/gs overlay wins
import dashboard
from scrapers import hunt_board as HB

YES = ["Sony C-37A tube microphone", "Sony C-37P condenser mic", "Sony C-56 microphone",
       "Sony C38B vintage mic", "Sony C-38 mic", "Vintage SONY C 37 A", "Sony c37p"]
NO = ["Sony C-37A shock mount", "Sony C-56 case", "Cable for Sony C-38", "Sony C-37A for parts",
      "Sony C-37P style clone", "Sony C-800G microphone", "Neumann U87", "Sony WH-1000XM4",
      "Wanted Sony C-37A", "C-37A microphone", "Sony C-37A power supply", "Sony C-56 windscreen"]
for t in YES:
    assert HB.kind_of(t) == "sonyc", (t, HB.kind_of(t), HB.__file__)
for t in NO:
    assert HB.kind_of(t) != "sonyc", t

rows = [
    {"title": "Sony C-37A mic", "price": "$900", "url": "http://x/1", "description": ""},
    {"title": "Sony C-56 mic", "price": "$1,700", "url": "http://x/2", "description": ""},
    {"title": "Sony C-37A shock mount", "price": "$300", "url": "http://x/3", "description": ""},
    {"title": "Sony C-37A mic", "price": "$900", "url": "http://x/4", "description": ""},  # duplicate
    {"title": "Sony C-38B mic", "price": "$80", "url": "http://x/5", "description": ""},  # under MIN_PRICE
]
out = HB.select(rows, junk_fn=lambda r: False)["sonyc"]
assert [c["hunt"]["price"] for c in out] == [900, 1700], out
assert all(c["hunt"]["limit"] is None and c["hunt"]["in_budget"] is None for c in out)
assert HB.last_seen_days(["sonyc"]).keys() == {"sonyc"}

with dashboard.app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/hunt", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200, r.status_code
    html = r.get_data(as_text=True)
    assert "Sony C-56 / C-38 / C-37 microphones" in html
    print("sony header:", re.findall(r"Sony C-56 / C-38[^<]*<span[^>]*>[^<]*", html))
print("OK")
