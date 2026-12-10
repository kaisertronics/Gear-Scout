import sys
sys.path.insert(0, "/tmp/gs")
import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
print(r.status_code, "chip" , b"\xf0\x9f\x8e\xa7 headphones" in r.data)
