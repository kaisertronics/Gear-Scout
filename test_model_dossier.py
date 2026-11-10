"""GET /model with a real key, a bogus key and an empty key: all must be 200."""
import sys

import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}

key = "neumann:u87ai"
try:
    from scrapers import market_value
    idx = market_value.index()
    if idx:
        key = max(idx, key=lambda k: idx[k][1])
except Exception as e:
    print("index unavailable:", type(e).__name__)

bad = 0
for label, url in (("real", "/model?key=" + key), ("bogus", "/model?key=zzz:nope123"),
                   ("empty", "/model?key="), ("none", "/model"), ("weird", "/model?key=%3Cb%3E|x"),
                   ("home", "/"), ("mics", "/mics")):
    r = c.get(url, headers=H)
    print(label, url, r.status_code, len(r.data))
    if r.status_code != 200:
        bad += 1
r = c.get("/model?key=" + key, headers=H)
print("has Used value:", b"Used value" in r.data, "| not-enough lines:", r.data.count(b"Not enough data yet"))
sys.exit(1 if bad else 0)
