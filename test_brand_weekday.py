import sys, time
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import brand_weekday as bw

# Pure logic: 10 Tuesday posts (2026-11-03 is a Tuesday), 8 spread drops.
rows = [("neve", "2026-11-03T15:00:00+00:00", None) for _ in range(10)]
rows += [("neve", "2026-11-%02dT15:00:00+00:00" % d, "2026-11-%02dT15:00:00+00:00" % (6 if i < 5 else 7)) for i, d in enumerate(range(10, 18))]
rows += [("api", "2026-11-0%dT15:00:00+00:00" % d, None) for d in range(1, 8)]  # only 7 samples
out = bw.summarize(rows)
print(out)
assert out["neve"]["posts"] is not None
assert "api" not in out
# spread: 8 posts over 7 days, top share 25% -> hidden
spread = [("x", "2026-11-%02dT15:00:00+00:00" % d, None) for d in range(1, 9)]
assert bw.summarize(spread) == {}
assert bw.summarize([("x", "garbage", "bad")] * 20) == {}

# Lookup never blocks and fills in later.
t = time.time()
first = bw.lookup(["neve"])
print("first lookup", round(time.time() - t, 4), first)
assert time.time() - t < 0.2
for _ in range(120):
    if not bw._state["running"] and bw._state["at"]:
        break
    time.sleep(0.5)
print("background ready:", bw._state["val"] is not None and len(bw._state["val"]), "brands")

# Render the page cold.
import dashboard
app = dashboard.app
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
t = time.time()
r = c.get("/starred-new", headers={"X-GearScout-Test": "1"})
print("first request (warms the page's other price/filter caches, not this feature)", round(time.time() - t, 2))
t = time.time()
r = c.get("/starred-new", headers={"X-GearScout-Test": "1"})
el = time.time() - t
print("starred-new status", r.status_code, "seconds", round(el, 2))
assert r.status_code == 200
assert el < 3
t = time.time()
bw.lookup(["neve", "api", "ssl"])
assert time.time() - t < 0.05, "lookup must be a memory read"
html = r.get_data(as_text=True)
print("has weekday line:", "Best days to watch" in html)
print("OK")
