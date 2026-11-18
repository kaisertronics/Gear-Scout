"""Camcorder mics ("Sony ECM-VG1 shotgun microphone") must not show as normal mic cards on Home.
Every Home strip passes ads through _decorate and _sf (accessory filter); a real studio mic must survive both."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dashboard
from datetime import datetime, timezone

now = datetime.now(timezone.utc).isoformat()


def mk(title, url, price="$120"):
    return {"title": title, "price": price, "url": url, "source": "craigslist", "first_seen": now,
            "posted_at": now, "description": "", "location": "Portland, OR"}


cam = mk("Sony ECM-VG1 shotgun microphone", "https://example.com/cam")
real = mk("Neumann U87 Ai large diaphragm microphone", "https://example.com/u87", "$1,500")

with dashboard.app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
    assert dashboard.load_config_raw().get("hide_accessories", True), "test assumes accessories are hidden"
    out = dashboard._decorate([dict(cam), dict(real)])
    titles = [l["title"] for l in out]
    print("after _decorate:", titles)
    assert not any("ECM-VG1" in t for t in titles), "camcorder mic still shown as a normal card"
    assert any("U87" in t for t in titles), "real mic wrongly dropped"
    for strip in ("new", "hot", "local", "deals", "feed"):
        kept = dashboard._sf([dict(cam), dict(real)], strip)
        kt = [l["title"] for l in kept]
        assert not any("ECM-VG1" in t for t in kt), "strip %s still shows camcorder mic" % strip
        print(strip, "->", kt)

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
html = r.get_data(as_text=True)
print("Home", r.status_code, len(html), "ECM-VG1 on page:", html.count("ECM-VG1"))
assert r.status_code == 200
assert "ECM-VG1" not in html
print("OK")
