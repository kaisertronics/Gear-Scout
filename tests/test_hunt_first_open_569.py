"""Item 569: /hunt first open. The 'may be sold' source scan and the hidden-ad signatures are served
from a stale copy while a background thread refreshes, and the warm-up builds the decorated Hunt lanes.
Pure unit checks, no network, nothing written.

Run (inside the dashboard container, files copied to /tmp/gs):
    docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/test_hunt_first_open_569.py
"""
import sys
import threading
import time

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import maybe_sold as MS, mic_focus as MF  # noqa: E402

# maybe_sold: a stale copy is returned at once and refreshed in the background
calls = []
def _slow_scan():
    time.sleep(0.4)
    calls.append(1)
    MS._cache.update(at=time.time(), map={"x": 1})
    return {"x": 1}
MS._scan = _slow_scan
MS._cache.update(at=time.time() - 1000, map={"old": 1}, busy=False)
t = time.perf_counter()
got = MS._load_map()
assert got == {"old": 1}, got            # stale answer straight away
assert time.perf_counter() - t < 0.2
for _ in range(50):
    if calls:
        break
    time.sleep(0.05)
assert calls, "background refresh never ran"
time.sleep(0.1)
assert MS._load_map() == {"x": 1}

# mic_focus hidden signatures: stale copy returned at once, background refresh keeps results the same shape
MF._hidden_cache.update(at=time.time() - 100, sigs={("a", "1")}, busy=None)
class _NoConn:
    def execute(self, *a, **k):
        raise AssertionError("page thread must not scan when a copy exists")
assert MF._hidden_sigs(_NoConn()) == {("a", "1")}
for _ in range(100):
    if MF._hidden_cache.get("busy") is None:
        break
    time.sleep(0.05)
print("ok")
