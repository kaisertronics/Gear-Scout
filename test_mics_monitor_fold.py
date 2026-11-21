from scrapers.enrich import is_monitor_only

assert is_monitor_only("Avantone CLA-10 monitor pair") is True
assert is_monitor_only("Neumann U87 Ai") is False
print("is_monitor_only ok")

import dashboard
app = dashboard.app
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/mics", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200, r.status_code
print("/mics 200 ok")
