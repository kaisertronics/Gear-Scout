import sys
sys.path.insert(0, "/tmp/gs")
import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
print("status", r.status_code, "chips", r.get_data(as_text=True).count("2 sellers, same price"))
