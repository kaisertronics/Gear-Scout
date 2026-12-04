"""bg_cache.refresh_if_stale: first use must not block; result arrives from the background."""
import time
from scrapers import bg_cache

cache = {"at": 0.0, "index": {}}


def rebuild():
    time.sleep(2)
    cache.update(at=time.time(), index={"k": 1})


t = time.time()
bg_cache.refresh_if_stale(cache, 60, rebuild)
bg_cache.refresh_if_stale(cache, 60, rebuild)  # second call must not start another build
took = time.time() - t
assert took < 0.5, took
assert cache["index"] == {}
for _ in range(60):
    if cache["index"]:
        break
    time.sleep(0.2)
assert cache["index"] == {"k": 1}
print("ok first use non-blocking", round(took, 3))
