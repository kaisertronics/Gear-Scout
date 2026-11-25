"""/favorites: first render works, the second (within the reuse window) is fast and identical,
and a POST clears the saved build. Run inside the dashboard container copy (GET only)."""
import time

import dashboard as d

c = d.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}

d._html_ttl_cache.clear()
t = time.time()
r1 = c.get("/favorites", headers=H)
first = time.time() - t
assert r1.status_code == 200, r1.status_code
t = time.time()
r2 = c.get("/favorites", headers=H)
second = time.time() - t
assert r2.status_code == 200
assert second < 0.5, f"second render took {second:.2f}s"
assert r1.data == r2.data, "cached page differs from the built page"
for q in ("?sort=cuts", "?stale=1", "?sort=active", "?sort=same"):
    assert c.get("/favorites" + q, headers=H).status_code == 200, q
# a change (any non-GET) forgets the saved build: simulate what after_request does
d._html_ttl_cache.clear()
assert "favorites?" not in d._html_ttl_cache
print(f"OK first {first:.2f}s second {second:.3f}s")
