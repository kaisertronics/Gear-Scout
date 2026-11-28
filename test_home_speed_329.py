"""Item 329: Home render speed. The 90-day seller counts are remembered for 5 minutes
(they were re-queried on each of the ~19 _decorate calls per render); content must be identical.
Run inside the dashboard container: python /tmp/gs/test_home_speed_329.py"""
import sys
import time
from datetime import datetime, timezone
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
import dashboard as D

fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


now = datetime.now(timezone.utc)
D._seller_counts_cache.update(at=0.0, data={})
fresh = D._seller_counts_compute(now)
cached1 = D._seller_counts_cached(now)
check("cached helper returns same content as a fresh query", cached1 == fresh)
t = time.time()
cached2 = D._seller_counts_cached(now)
check("second call is served from the cache", cached2 is cached1 and time.time() - t < 0.01)
check("counts are keyed (source, seller) -> int",
      all(isinstance(k, tuple) and len(k) == 2 and isinstance(v, int) for k, v in list(cached1.items())[:50]))

c = D.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
check("/ returns 200", r.status_code == 200)

with D.app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
    D._home_page()  # warm
    t = time.time()
    html = D._home_page()
    took = time.time() - t
    check("Home renders (warm) in under 1 s: %.2fs" % took, took < 1.0 and len(html) > 1000)

print("FAILED: %s" % fails if fails else "all passed")
sys.exit(1 if fails else 0)
