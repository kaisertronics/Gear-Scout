"""_decorate remembers per-ad results briefly (item 275): same output, faster."""
import copy
import json
import sys
import time

import dashboard
from scrapers.store import recent_listings

rows = recent_listings(1500)
assert rows, "no listings to test with"


def run(data, path="/deals"):
    data = copy.deepcopy(data)
    with dashboard.app.test_request_context(path, headers={"X-GearScout-Test": "1"}):
        t = time.time()
        out = dashboard._decorate(data)
        took = time.time() - t
        return took, _dump(out)


def _dump(out):
    # age_days / auction countdowns move with the clock, so they are left out
    return json.dumps([{k: v for k, v in l.items() if k not in ("age_days", "auction_left", "watched_auction")}
                       for l in out], sort_keys=True, default=str)


dashboard._decorate_cache_on = False
run(rows)  # warm up the other caches
t_off, out_off = min((run(rows) for _ in range(2)), key=lambda x: x[0])

dashboard._decorate_cache_on = True
dashboard._decorate_cache.clear()
t_cold, out_cold = run(rows)
t_warm, out_warm = min((run(rows) for _ in range(2)), key=lambda x: x[0])
print(f"cache off {t_off:.2f}s | cache on, cold {t_cold:.2f}s | warm {t_warm:.2f}s")
if out_cold != out_off:
    a_, b_ = json.loads(out_off), json.loads(out_cold)
    print(len(a_), len(b_))
    for x, y in zip(a_, b_):
        if x != y:
            print({k: (x.get(k), y.get(k)) for k in set(x) | set(y) if x.get(k) != y.get(k)})
            break
assert out_cold == out_off, "cold cache changed output"
assert out_warm == out_off, "warm cache changed output"
assert t_warm < t_off * 0.9, "no speedup"

# Callers edit price_ctx (deal=False); that must never leak into later builds.
with dashboard.app.test_request_context("/deals", headers={"X-GearScout-Test": "1"}):
    first = dashboard._decorate(copy.deepcopy(rows))
    for l in first:
        if l.get("price_ctx"):
            l["price_ctx"]["deal"] = "POISON"
    second = dashboard._decorate(copy.deepcopy(rows))
assert not any((l.get("price_ctx") or {}).get("deal") == "POISON" for l in second), "shared dict leaked"

# A changed price or title must miss the cache.
base = next(r for r in rows if r.get("price") and r.get("title"))
a = copy.deepcopy(base)
b = copy.deepcopy(base)
b["price"] = "$1"
c = copy.deepcopy(base)
c["title"] = "SOLD " + (base["title"] or "") + " for parts not working"
with dashboard.app.test_request_context("/deals", headers={"X-GearScout-Test": "1"}):
    dashboard._decorate([a])
    dashboard._decorate_cache_on = False
    ref_b = dashboard._decorate([copy.deepcopy(b)])
    ref_c = dashboard._decorate([copy.deepcopy(c)])
    dashboard._decorate_cache_on = True
    got_b = dashboard._decorate([b])
    got_c = dashboard._decorate([c])
assert _dump(ref_b) == _dump(got_b), "price change not respected"
assert _dump(ref_c) == _dump(got_c), "title change not respected"
print("OK")
sys.exit(0)
