"""/health must render fast once warm: the slow reports come from background caches.
GET only; reads the real stored data, changes nothing. Run inside the dashboard container."""
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dashboard as d
from scrapers import bg_cache

H = {"X-GearScout-Test": "1"}


def _quiet(before, timeout=120.0):
    """Wait until the background refresh threads the first render started have finished."""
    bg_cache.wait_idle(timeout)
    end = time.time() + timeout
    while time.time() < end:
        if len([t for t in threading.enumerate() if t.is_alive()]) <= before:
            return
        time.sleep(0.3)


def test_health_warm_render_is_fast():
    c = d.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    before = len([t for t in threading.enumerate() if t.is_alive()])
    r1 = c.get("/health", headers=H)  # cold: starts the background refreshes
    assert r1.status_code == 200
    _quiet(before)
    time.sleep(1)
    t0 = time.time()
    r2 = c.get("/health", headers=H)
    took = time.time() - t0
    print("warm /health: %.2fs" % took)
    assert r2.status_code == 200
    assert took < 3.0, "warm /health took %.2fs" % took
    assert b"Health" in r2.data or len(r2.data) > 1000


def test_health_repeat_renders_fast_while_background_is_busy():
    """Repeat views must not wait on the page's own database reads even while the background
    reports (several minutes of work on the 300 MB ads table) are still running."""
    c = d.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    assert c.get("/health", headers=H).status_code == 200  # cold: starts the refreshes
    for i in range(3):
        time.sleep(2)
        t0 = time.time()
        r = c.get("/health", headers=H)
        took = time.time() - t0
        print("repeat /health #%d (background busy): %.2fs" % (i + 1, took))
        assert r.status_code == 200
        assert took < 3.0, "repeat /health #%d took %.2fs" % (i + 1, took)


if __name__ == "__main__":
    test_health_warm_render_is_fast()
    test_health_repeat_renders_fast_while_background_is_busy()
    print("ok")
