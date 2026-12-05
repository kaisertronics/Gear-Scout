"""/health must never compute its slow sections on the page's own time (build_next 506):
a cold open returns quickly with an 'updating' note, a later open shows the saved copy."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dashboard
from scrapers import bg_cache

slow_calls = []


def slow():
    slow_calls.append(1)
    time.sleep(1.5)
    return "saved copy"


# 1. the cache helper returns the default at once, even though the compute is slow
t = time.time()
v = dashboard._health_cached("speedtest_506", slow, "empty")
assert v == "empty", v
assert time.time() - t < 0.5, "helper waited for the slow compute"
assert not bg_cache.filled("health-sec-speedtest_506")

# 2. once the background copy is built, the next call serves it (no new compute needed)
assert bg_cache.wait_idle(20)
assert dashboard._health_cached("speedtest_506", slow, "empty") == "saved copy"
assert len(slow_calls) == 1

# 3. a failing rebuild keeps the previous copy
def boom():
    raise RuntimeError("x")
assert dashboard._health_cached("speedtest_506", boom, "empty", ttl=0) == "saved copy"
bg_cache.wait_idle(20)
assert dashboard._health_cached("speedtest_506", boom, "empty", ttl=10) == "saved copy"

# 4. the page: slow sections are stubbed with 2 s sleeps; cold open must still be fast and 200
import scrapers.push_open_rate as por
import scrapers.store as store
orig_or, orig_gone = por.open_rates, store.gone_report
por.open_rates = lambda n=50: (time.sleep(2), [])[1]
store.gone_report = lambda d=7: (time.sleep(2), {"total": 0, "rows": []})[1]
try:
    for k in dashboard._HEALTH_SLOW_KEYS:
        bg_cache._state.pop("health-sec-" + k, None)
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    c.get("/health", headers={"X-GearScout-Test": "1"})  # warm imports and other caches
    bg_cache.wait_idle(30)
    for k in dashboard._HEALTH_SLOW_KEYS:
        bg_cache._state.pop("health-sec-" + k, None)
    t = time.time()
    r = c.get("/health", headers={"X-GearScout-Test": "1"})
    took = time.time() - t
    assert r.status_code == 200, r.status_code
    assert took < 1.5, "cold /health waited on slow sections: %.2f s" % took
    assert b"health-updating" in r.data
finally:
    por.open_rates, store.gone_report = orig_or, orig_gone
    bg_cache.wait_idle(30)
print("ok")
