import time
import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for i in range(2):
    t = time.time()
    r = c.get("/favorites", headers={"X-GearScout-Test": "1"})
    print("favorites", r.status_code, "%.2fs" % (time.time() - t))
    assert r.status_code == 200
