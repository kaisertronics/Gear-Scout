"""Renders /starred-new twice; the second open must come from the 90s cache (under 1s)."""
import time

import dashboard

app = dashboard.app
app.config["TESTING"] = True
client = app.test_client()
with client.session_transaction() as s:
    s["authenticated"] = True

hdr = {"X-GearScout-Test": "1"}
t0 = time.time()
r1 = client.get("/starred-new", headers=hdr)
d1 = time.time() - t0
t0 = time.time()
r2 = client.get("/starred-new", headers=hdr)
d2 = time.time() - t0
print("first %.2fs (%s), second %.2fs (%s)" % (d1, r1.status_code, d2, r2.status_code))
assert r1.status_code == 200
assert r2.status_code == 200
assert d2 < 1.0, "second open was slow: %.2fs" % d2
print("OK")
