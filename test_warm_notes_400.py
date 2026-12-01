import time
from scrapers import seen_cheaper as SC, sold_for_note as SFN
t = time.time()
for m in (SC, SFN):
    m._cache["at"] = time.time() - 16 * 60  # pretend 16 minutes old
    if time.time() - m._cache["at"] > 15 * 60:
        m._cache["at"] = 0.0
    m._load()
    assert m._cache["at"] > 0, "not refreshed"
print("cold refresh", round(time.time() - t, 1), "s")
t = time.time()
for m in (SC, SFN):
    m._load()
dt = time.time() - t
assert dt < 0.05, dt
print("warm", round(dt, 4), "s OK")
