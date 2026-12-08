import threading
import time

import dashboard as D


def test_repeat_is_cached():
    D._hunt_page_cache.clear()
    calls = []

    def slow():
        calls.append(1)
        time.sleep(0.3)
        return {"n": len(calls)}

    a = D._swr_cached("t568", slow, ttl=60)
    t = time.perf_counter()
    b = D._swr_cached("t568", slow, ttl=60)
    assert time.perf_counter() - t < 0.05
    assert a is b and len(calls) == 1


def test_concurrent_builds_once():
    D._hunt_page_cache.clear()
    calls = []

    def slow():
        calls.append(1)
        time.sleep(0.3)
        return {"ok": 1}

    ts = [threading.Thread(target=D._swr_cached, args=("t568c", slow, 60)) for _ in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(calls) == 1


def test_stale_served_instantly_then_refreshed():
    D._hunt_page_cache.clear()
    n = []

    def slow():
        n.append(1)
        time.sleep(0.3)
        return {"v": len(n)}

    D._swr_cached("t568s", slow, ttl=0.05)
    time.sleep(0.1)
    t = time.perf_counter()
    old = D._swr_cached("t568s", slow, ttl=0.05)
    assert time.perf_counter() - t < 0.1 and old["v"] == 1
    time.sleep(0.6)
    assert D._hunt_page_cache["t568s"][1]["v"] == 2


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
