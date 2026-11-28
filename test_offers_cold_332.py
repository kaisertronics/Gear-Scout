"""/offers must open fast with cold caches (heavy parts fill in via bg_cache)."""
import sys
import time

sys.path.insert(0, "/tmp/gs")
import dashboard as d
from scrapers import bg_cache

c = d.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for k in ("offers-coach", "offers-older"):
    try:
        bg_cache._state.pop(k, None)
    except Exception:
        pass
st = time.time()
r = c.get("/offers", headers={"X-GearScout-Test": "1"})
el = time.time() - st
print("status", r.status_code, "secs", round(el, 2))
assert r.status_code == 200
assert el < 5, "cold /offers too slow"
bg_cache.wait_idle(60)
r2 = c.get("/offers", headers={"X-GearScout-Test": "1"})
assert r2.status_code == 200
print("warm ok")
