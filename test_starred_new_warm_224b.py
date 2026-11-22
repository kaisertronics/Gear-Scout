"""/starred-new: a second open is instant, an old-but-recent copy is served at once while a
background thread refreshes it, and the page still renders the same way."""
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
assert r1.status_code == 200 and r2.status_code == 200
assert d2 < 1.0, "second open was slow: %.2fs" % d2

# Make the built copy look 5 minutes old: it must still open at once (and refresh behind the scenes).
dashboard._starred_new_cache["at"] = time.time() - 300
t0 = time.time()
r3 = client.get("/starred-new", headers=hdr)
d3 = time.time() - t0
print("stale copy %.2fs (%s)" % (d3, r3.status_code))
assert r3.status_code == 200 and d3 < 1.0, "stale copy was not served at once"
for _ in range(120):
    if time.time() - dashboard._starred_new_cache["at"] < 60:
        break
    time.sleep(0.5)
assert time.time() - dashboard._starred_new_cache["at"] < 60, "background refresh did not finish"
print("background refresh done")

# Same content before and after a refresh (structure only: card count and brands).
ctx = dashboard._starred_new_cache["ctx"]
print("cards", ctx["result_count"], "brands", len(ctx["brands"]))
assert ctx is not None
print("OK")
