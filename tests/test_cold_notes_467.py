"""Item 467: sold-for note, last-sold map and sale stats never make a page wait on a cold start."""
import sys
import threading
import time
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import last_sold as ls, learning, sold_for_note as sfn


def _wait(pred, secs=5.0):
    end = time.time() + secs
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.02)
    return False


def run():
    bad = []
    gate = threading.Event()

    # last_sold: cold -> {} at once, background fills it
    def slow_rows():
        gate.wait(5)
        return [("u1", "Shure SM7B Dynamic Microphone", 280, "2099-01-01T00:00:00+00:00")]
    ls._load_rows = slow_rows
    ls._cache.update(at=0.0, map=None)
    t = time.time()
    m = ls._map()
    if m != {} or time.time() - t > 0.5:
        bad.append(("last_sold cold must return {} fast", m))
    gate.set()
    if not _wait(lambda: ls._cache["map"]):
        bad.append(("last_sold background never filled", None))

    # sold_for_note: cold -> {} at once, background fills it
    gate2 = threading.Event()

    def slow_scan():
        gate2.wait(5)
        sfn._cache.update(at=time.time(), map={"x:y": [1, 2]})
        return sfn._cache["map"]
    sfn._scan = slow_scan
    sfn._cache.update(at=0.0, map={})
    t = time.time()
    m = sfn._load()
    if m != {} or time.time() - t > 0.5:
        bad.append(("sold_for_note cold must return {} fast", m))
    gate2.set()
    if not _wait(lambda: sfn._cache["map"]):
        bad.append(("sold_for_note background never filled", None))

    # sale_stats_nowait: cold -> {} at once, background fills it
    gate3 = threading.Event()

    def slow_stats(max_age_seconds=600):
        gate3.wait(5)
        learning._sales_cache.update(at=learning.datetime.now(learning.timezone.utc), stats={"k": {"n": 3}})
        return learning._sales_cache["stats"]
    learning.sale_stats = slow_stats
    learning._sales_cache.update(at=None, stats=None)
    t = time.time()
    s = learning.sale_stats_nowait()
    if s != {} or time.time() - t > 0.5:
        bad.append(("sale_stats_nowait cold must return {} fast", s))
    gate3.set()
    if not _wait(lambda: learning._sales_cache["stats"]):
        bad.append(("sale_stats background never filled", None))
    if learning.sale_stats_nowait() != {"k": {"n": 3}}:
        bad.append(("sale_stats_nowait warm", None))
    return bad


if __name__ == "__main__":
    b = run()
    print("FAIL" if b else "OK", b)
    sys.exit(1 if b else 0)
