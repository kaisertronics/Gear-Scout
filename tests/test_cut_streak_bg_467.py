"""Item 467 slice 5: the first cut-streak price-history read never makes a page wait."""
import sys
import time
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
import dashboard
from scrapers import store


def run():
    bad = []
    real = store.price_history_for

    def slow(ids):
        time.sleep(1.0)
        return {}
    store.price_history_for = slow
    dashboard._CUT_WARM.clear()
    dashboard._CUT_CACHE.clear()
    dashboard._cut_boot_busy[0] = False
    try:
        t = time.time()
        r = dashboard._cut_streak({"global_id": "g1"})
        dashboard._cut_streak({"global_id": "g2"})
        if time.time() - t > 0.5:
            bad.append(("cold lookup waited", round(time.time() - t, 2)))
        if r is not None:
            bad.append(("cold lookup should show no tag", r))
        end = time.time() + 6
        while time.time() < end and not dashboard._CUT_WARM.is_set():
            time.sleep(0.02)
        if not dashboard._CUT_WARM.is_set():
            bad.append(("warm-up never finished", None))
        if "g1" not in dashboard._CUT_CACHE:
            bad.append(("asked-for ad was not filled in the background", None))
        t = time.time()
        dashboard._cut_streak({"global_id": "g3"})
        if time.time() - t > 0.5:
            bad.append(("later lookup blocked the page", round(time.time() - t, 2)))
    finally:
        store.price_history_for = real
    return bad


if __name__ == "__main__":
    b = run()
    print("FAIL" if b else "OK", b)
    sys.exit(1 if b else 0)
