import json
import dashboard

json.load(open("static/changelog.json"))
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/health", headers={"X-GearScout-Test": "1"})
print("health status", r.status_code)
assert r.status_code == 200
