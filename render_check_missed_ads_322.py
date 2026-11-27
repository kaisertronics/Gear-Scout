import sys
sys.path.insert(0, "/tmp/gs")
import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/health", headers={"X-GearScout-Test": "1"})
print(r.status_code, b"missed-ads" in r.data)
