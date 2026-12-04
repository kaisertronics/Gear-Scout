"""Times the first GET /favorites in a fresh process (run inside the dashboard container
from /tmp/gs after docker cp). Also checks /, /mics, /deals, /favorites return 200."""
import sys
import time
sys.path.insert(0, "/tmp/gs")
import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}
t = time.time()
r = c.get("/favorites", headers=H)
print("cold /favorites", r.status_code, round(time.time() - t, 2), "s")
t = time.time()
r = c.get("/favorites", headers=H)
print("second /favorites", r.status_code, round(time.time() - t, 2), "s")
for p in ("/", "/mics", "/deals", "/favorites"):
    t = time.time()
    r = c.get(p, headers=H)
    print(p, r.status_code, round(time.time() - t, 2), "s")
