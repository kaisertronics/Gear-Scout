"""Deals page speed + still shows cards. Run in the dashboard container copy:
docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/test_deals_speed.py
(first page load may wait for the Deals list to be built once; later loads must be fast)"""
import sys
import time

sys.path.insert(0, "/tmp/gs")
import dashboard

dashboard._snapshot_save = lambda *a, **k: None  # the test must not overwrite the live saved copy
H = {"X-GearScout-Test": "1"}
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True

r = c.get("/deals", headers=H)  # may build the list once
assert r.status_code == 200, r.status_code
times = []
for _ in range(3):
    t = time.time()
    r = c.get("/deals", headers=H)
    times.append(time.time() - t)
    assert r.status_code == 200
body = r.get_data(as_text=True)
assert "listing-card" in body, "no cards on /deals"
print("cards:", body.count('class="listing-card'), "warm times:", [round(x, 2) for x in times])
assert max(times) < 1.5, times

# cable-family check still answers the same as before
from scrapers import cable_family as cf
assert cf.title_matches("Hosa DTP-802", "HOSA 6 ft DB25 to 8 TRS cables (2)")
assert not cf.title_matches("Hosa DTP-802", "Shure SM7B microphone")
assert not cf.title_matches("Hosa DTP-802", "Hosa DTM-803 DB25 to XLR snake")
assert cf.title_matches("Hosa STX-805F", "STX-805 snake 8 channel")
print("OK")
