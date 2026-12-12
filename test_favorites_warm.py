"""Item 616: the favorites warm helper runs and fills the cache (fake data, no real render)."""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import bg_cache, favorites_warm as FW, freshness as FR

# 1. prime_first_seen rebuilds an old index and skips a young one (fake loader, no database)
calls = []
FR._relists.update(at=0.0, first={})
orig = FR._first_seen_by_sig


def fake(force=False):
    calls.append(1)
    FR._relists.update(at=time.time(), first={("x", "y"): "2026-01-01"})
    return FR._relists["first"]


FR._first_seen_by_sig = fake
try:
    assert FW.prime_first_seen() is True and len(calls) == 1
    assert FW.prime_first_seen() is False and len(calls) == 1  # young: left alone
    FR._relists["at"] = time.time() - 700
    assert FW.prime_first_seen() is True and len(calls) == 2
finally:
    FR._first_seen_by_sig = orig

# 2. warm() stores the built page; a failing render never raises
box = {}
assert FW.warm(lambda: "<html>ok</html>", lambda h: box.update(html=h)) is True
assert box["html"] == "<html>ok</html>"


def boom():
    raise RuntimeError("x")


assert FW.warm(boom, lambda h: box.update(html="bad")) is False and box["html"] == "<html>ok</html>"

# 3. kick() fills the cache from a background thread and does not wait
box.clear()
t0 = time.time()
FW.kick(lambda: (time.sleep(0.5), "<p>slow</p>")[1], lambda h: box.update(html=h), secs=0)
assert time.time() - t0 < 0.3, "kick must not wait"
assert bg_cache.wait_idle(10)
assert box.get("html") == "<p>slow</p>" and bg_cache.filled(FW.KEY)

# 4. watch(): warms at start, again only after a scrape marker changes
with tempfile.TemporaryDirectory() as d:
    mark = os.path.join(d, "last_sweep.json")
    open(mark, "w").write("{}")
    os.utime(mark, (1000, 1000))
    runs, ticks = [], []

    def sleeper(_):
        ticks.append(1)
        if len(ticks) == 2:
            os.utime(mark, (2000, 2000))  # a scrape finished

    FW.watch(lambda: "p", lambda h: runs.append(h), 0, (mark,), stop=lambda: len(ticks) >= 4, sleep=sleeper)
    assert len(runs) == 2, runs  # start + after the scrape, not every tick
# 5. the slow row scan is kept apart from the notes: loaded once, reused, refreshed when old
from scrapers import starred_lowest as SL
n = []
orig_rows = SL._load_rows
SL._load_rows = lambda p: (n.append(1), [{"url": "u"}])[1]
try:
    SL._cache.pop("rows", None)
    assert SL.rows_cached("x") == [{"url": "u"}] and len(n) == 1
    SL.rows_cached("x")
    assert len(n) == 1
    SL.rows_cached("x", max_age=0)
    assert len(n) == 2
finally:
    SL._load_rows = orig_rows
    SL._cache.pop("rows", None)
print("test_favorites_warm: OK")
