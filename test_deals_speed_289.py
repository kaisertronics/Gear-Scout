"""Item 289: the cached freshness check returns the same answer twice and is faster the second time."""
import time

import dashboard
from scrapers import freshness


def test_stale_cache_same_and_faster():
    calls = []

    def slow_stale(urls, live_only=False):
        calls.append(1)
        time.sleep(0.2)
        return {u: "old" for u in urls if u.endswith("/old")}

    real = freshness.stale_urls
    freshness.stale_urls = slow_stale
    dashboard._stale_cache.clear()
    try:
        urls = ["https://x/a", "https://x/b/old", "https://x/c"]
        t = time.time()
        first = dashboard._stale_urls_cached(urls)
        t1 = time.time() - t
        t = time.time()
        second = dashboard._stale_urls_cached(urls)
        t2 = time.time() - t
    finally:
        freshness.stale_urls = real
        dashboard._stale_cache.clear()
    assert first == second == {"https://x/b/old": "old"}
    assert len(calls) == 1
    assert t2 < t1


if __name__ == "__main__":
    test_stale_cache_same_and_faster()
    print("ok")
