"""build_next 465: /health caches its slow sections for 10 minutes.
Run: python3 test_health_cache_465.py  (inside the dashboard container or anywhere /data exists)."""
import time

import dashboard


def _render(client):
    t = time.perf_counter()
    r = client.get("/health", headers={"X-GearScout-Test": "1"})
    return r, time.perf_counter() - t


def main():
    client = dashboard.app.test_client()
    with client.session_transaction() as s:
        s["authenticated"] = True
    dashboard._health_cache.clear()
    r1, t1 = _render(client)
    assert r1.status_code == 200, r1.status_code
    assert dashboard._health_cache, "nothing was cached"
    r2, t2 = _render(client)
    assert r2.status_code == 200, r2.status_code
    print("first %.2fs, second %.2fs, cached sections: %d" % (t1, t2, len(dashboard._health_cache)))
    assert t2 < t1, "second render was not faster"

    # stale-safe: a failing recompute serves the previous value
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] > 1:
            raise RuntimeError("boom")
        return "ok"

    assert dashboard._health_cached("t465", flaky, "d", ttl=0) == "ok"
    assert dashboard._health_cached("t465", flaky, "d", ttl=0) == "ok"
    assert dashboard._health_cached("t465-new", lambda: 1 / 0, "d") == "d"
    print("OK")


if __name__ == "__main__":
    main()
