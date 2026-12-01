"""Home page timing: renders "/" with the Flask test client and prints how long each
part of the build takes (cold first render, then warm). Read-only: no POSTs, no saved settings.

Run (inside the dashboard container, files copied to /tmp/gs):
    docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/test_home_timing.py
"""
import sys
import time
from collections import defaultdict

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
import dashboard as D  # noqa: E402

timings = defaultdict(float)
calls = defaultdict(int)


def timed(label, fn):
    def wrap(*a, **k):
        t0 = time.perf_counter()
        try:
            return fn(*a, **k)
        finally:
            timings[label] += time.perf_counter() - t0
            calls[label] += 1
    return wrap


# Per-part timers (they only measure; behaviour is untouched).
D._mics_ctx = timed("_mics_ctx", D._mics_ctx)
D._feed_items = timed("_feed_items", D._feed_items)
D._sf = timed("_sf (junk filter)", D._sf)
D._decorate = timed("_decorate", D._decorate)
_orig_finder_cards = D._finder_cards
D._finder_cards = lambda name, *a, **k: timed("strip:" + name, _orig_finder_cards)(name, *a, **k)
_orig_cached_find = D._cached_find
D._cached_find = lambda name, *a, **k: timed("find:" + name, _orig_cached_find)(name, *a, **k)
D._home_page = timed("_home_page TOTAL", D._home_page)

c = D.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}


def get(label):
    t0 = time.perf_counter()
    r = c.get("/", headers=H)
    dt = time.perf_counter() - t0
    print("%-28s status %s  %.2f s  (%d bytes)" % (label, r.status_code, dt, len(r.data)))
    return dt


def show(title):
    print("--- " + title)
    for k, v in sorted(timings.items(), key=lambda kv: -kv[1])[:20]:
        print("  %-28s %6.2f s  (%d calls)" % (k, v, calls[k]))
    timings.clear()
    calls.clear()


D._page_warm["home"].set()  # behave like a running site, not the first minutes after a restart


def wait_job():
    job = D._page_jobs.get("home")
    if job is not None:
        try:
            job.result(timeout=120)
        except Exception as e:
            print("  render error:", e)


D._html_ttl_cache.clear()
get("open 1 (nothing cached)")
wait_job()
show("slowest parts of the build behind open 1")
D._html_ttl_cache.clear()
D._finder_cache.clear()
get("open 2 (finders cold too)")
wait_job()
show("slowest parts of the build behind open 2")
for i in (3, 4, 5):
    get("open %d (after a build)" % i)
wait_job()

# Pages must still answer 200
bad = []
for path in ("/", "/dashboard", "/deals", "/mics", "/telex", "/favorites", "/health", "/local"):
    r = c.get(path, headers=H)
    if r.status_code != 200:
        bad.append((path, r.status_code))
print("non-200 pages:", bad)
