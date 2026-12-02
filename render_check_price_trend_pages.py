import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for path in ("/", "/mics"):
    r = c.get(path, headers={"X-GearScout-Test": "1"})
    print(path, r.status_code, len(r.data))
    assert r.status_code == 200
from scrapers.price_trend import _build
print("trend models:", len(_build()))
