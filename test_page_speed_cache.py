"""Home/Mics speed cache: the page built from the cache must equal a fresh build, the
second view must be faster, and changing something (a POST) must drop the cache.
Run inside the dashboard container (needs /data):
  docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/test_page_speed_cache.py"""
import time

import dashboard as d

app = d.app
H = {"X-GearScout-Test": "1"}


def client():
    c = app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    return c


def get(c, path):
    t = time.perf_counter()
    r = c.get(path, headers=H)
    return r, time.perf_counter() - t


def main():
    c = client()
    d._page_warm["mics"].set()  # skip the "saved copy" shortcut: test the real build
    get(c, "/mics?warmup=1")  # loads the long-lived caches (market, sale stats...)
    d._html_ttl_cache.clear()
    r1, t1 = get(c, "/mics")
    d._html_ttl_cache.clear()
    r_fresh, t_fresh = get(c, "/mics")
    r2, t2 = get(c, "/mics")  # served from the cache
    assert r1.status_code == r2.status_code == 200
    assert r2.data == r_fresh.data, "cached page differs from a freshly built one"
    assert "mics" in d._html_ttl_cache
    assert t2 < t_fresh and t2 < 0.5, f"second view not faster: {t2:.3f}s vs {t_fresh:.3f}s"
    # "/" is the Mic Focus page when mic focus is on: same cache
    r3, t3 = get(c, "/")
    assert r3.status_code == 200 and t3 < 0.5, f"/ took {t3:.3f}s"
    # TTL: an old entry is rebuilt
    d._html_ttl_cache["mics"] = (time.time() - d.HTML_TTL - 1, "STALE")
    r4, _ = get(c, "/mics")
    assert b"STALE" not in r4.data
    # A change (any POST) forgets the cached page
    assert d._ttl_html("x", lambda: "a") == "a" and d._ttl_html("x", lambda: "b") == "a"
    c.post("/definitely-not-a-route")
    assert not d._html_ttl_cache, "a POST did not clear the page cache"
    print(f"OK  build {t_fresh:.2f}s -> cached {t2:.3f}s  (first {t1:.2f}s, / {t3:.3f}s)")


if __name__ == "__main__":
    main()
