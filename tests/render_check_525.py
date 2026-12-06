import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dashboard

c = dashboard.app.test_client()
H = {"X-GearScout-Test": "1"}
with c.session_transaction() as s:
    s["authenticated"] = True
for p in ("/", "/mics", "/check"):
    print(p, c.get(p, headers=H).status_code)
for t in ("Neumann U87 Ai", "Shure SM7B", "Universal Audio 1176LN", "Neve 1073"):
    r = c.post("/check", headers=H, data={"title": t, "price": "500", "description": "works"})
    print(t, r.status_code, b"Cheapest similar" in r.data, dashboard._check_similar(t))
