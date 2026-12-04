"""Item 467: the seller-count query never runs on the page thread; stale counts are kept meanwhile."""
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dashboard

gate = threading.Event()
calls = []


def slow(now):
    calls.append(threading.get_ident())
    gate.wait(5)
    return {("eBay", "bob"): 3}


dashboard._seller_counts_compute = slow
dashboard._seller_counts_cache.update(at=0.0, data={})
t = time.time()
first = dashboard._seller_counts_cached(datetime.now(timezone.utc))
assert time.time() - t < 0.5 and first == {}, "first call must not wait"
dashboard._seller_counts_cached(datetime.now(timezone.utc))  # second call must not start another
gate.set()
for _ in range(50):
    if dashboard._seller_counts_cache["data"]:
        break
    time.sleep(0.1)
assert dashboard._seller_counts_cache["data"] == {("eBay", "bob"): 3}
assert len(calls) == 1 and calls[0] != threading.get_ident()
assert dashboard._seller_counts_cached(datetime.now(timezone.utc)) == {("eBay", "bob"): 3}

# stale counts are served while a refresh runs
dashboard._seller_counts_cache["at"] = 0.0
gate.clear()
assert dashboard._seller_counts_cached(datetime.now(timezone.utc)) == {("eBay", "bob"): 3}
gate.set()
print("ok")
