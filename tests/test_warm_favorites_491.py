"""Plain script: python3 tests/test_warm_favorites_491.py
The warm-up builds /favorites under the same cache key the page uses, and logs the time."""
import inspect
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dashboard as D

# 1) Warm pass calls the favorites helper, ahead of the slow Mics page.
src = inspect.getsource(D._keep_caches_warm)
assert "_warm_favorites()" in src
assert src.index("_warm_favorites()") < src.index('_page_save("mics"')

# 2) The helper fills the key the route reads, and logs its build time.
records = []


class H(logging.Handler):
    def emit(self, r):
        records.append(r.getMessage())


h = H()
logging.getLogger().addHandler(h)
logging.getLogger().setLevel(logging.INFO)
D._html_ttl_cache.pop("favorites?", None)
assert D._warm_favorites() is True
assert "favorites?" in D._html_ttl_cache
assert any("favorites built in" in m for m in records), records

# 3) Pages still render.
c = D.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for p in ("/favorites", "/", "/mics"):
    r = c.get(p, headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200, (p, r.status_code)
print("ok")
