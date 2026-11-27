"""Item 320: repeat Telex-list matching is remembered; answers stay identical.
Run inside the dashboard container: python /tmp/gs/test_telex_cache_320.py"""
import sys, time, json
sys.path.insert(0, "/tmp/gs")
import dashboard
from scrapers import wanted

H = {"X-GearScout-Test": "1"}


def build():
    t = time.time()
    with dashboard.app.test_request_context("/starred-new"):
        ctx = dashboard._starred_new_context()
    return ctx, time.time() - t


# 1. unit check: cached == uncached, and a new matcher list resets the memory
ms = wanted.matchers(dashboard.load_config_raw())
titles = ["Neve 1073 preamp", "Distressor compressor", "XLR cable 10ft", "Random thing", ""]
for t in titles:
    assert wanted.match(t, "$900", ms) == wanted._match_uncached(t, "$900", ms), t
    assert wanted.match(t, "$900", ms) == wanted._match_uncached(t, "$900", ms), t
ms2 = list(ms)
wanted.match("Neve 1073 preamp", "$900", ms2)
assert wanted._match_cache["ms"] is ms2

# 2. page check: two consecutive builds identical, second no slower
wanted._match_cache.update(ms=None, d={})
a, ta = build()
b, tb = build()
import re


def norm(x):  # age_days ticks with the clock; weekdays is filled by a background thread
    x = {k: v for k, v in x.items() if k != "weekdays"}
    return re.sub(r'"age_days": [0-9.e-]+', '"age_days": 0', json.dumps(x, sort_keys=True, default=str))


same = norm(a) == norm(b)
print("build1 %.2fs  build2 %.2fs  identical=%s" % (ta, tb, same))
assert same
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/starred-new", headers=H)
print("page status", r.status_code)
assert r.status_code == 200
print("OK")
