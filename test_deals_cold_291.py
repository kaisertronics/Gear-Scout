"""Item 291: first /deals after a restart is fast.
 - the warm-up loop pre-builds /deals (data + one render) early and again at the end
 - the market-value index and the similar-listings index are saved to disk and reloaded
   (served as stale, rebuilt behind), so a fresh process doesn't rebuild them on the page
 - /deals still answers 200
Run inside the dashboard container with a throw-away cache dir (GEARSCOUT_CACHE_DIR)."""
import inspect
import os
import tempfile
import time

os.environ.setdefault("GEARSCOUT_CACHE_DIR", tempfile.mkdtemp(prefix="gs291_"))
import dashboard as D
from scrapers import comps, diskcache, market_value as mv

# 1. warm-up wiring
calls = {"all_deals": 0, "deals_page": 0}
real_all, real_deals = D._all_deals, D.deals
D._all_deals = lambda background=False: calls.__setitem__("all_deals", calls["all_deals"] + 1) or {"trusted": [], "rough": []}
D.deals = lambda: calls.__setitem__("deals_page", calls["deals_page"] + 1) or ""
try:
    D._deals_prewarm()
finally:
    D._all_deals, D.deals = real_all, real_deals
assert calls == {"all_deals": 1, "deals_page": 1}, calls
src = inspect.getsource(D._keep_caches_warm)
assert src.count("_deals_prewarm()") >= 2, "warm-up loop must call the deals pre-build"

# 2. market-value index: build -> saved -> a "fresh process" (emptied cache) reloads it instantly
t = time.time()
idx = mv.index()
built = time.time() - t
assert diskcache.load("market_value_index") is not None, "index was not saved"
saved = {k: mv._cache.get(k) for k in mv._SAVED_KEYS}
for k in mv._SAVED_KEYS:
    mv._cache[k] = None if k in ("idx", "sold", "tiers", "pairs", "samples") else {}
mv._cache["at"] = 0.0
t = time.time()
idx2 = mv.index()
reloaded = time.time() - t
assert idx2 == saved["idx"] and mv._cache["sold"] == saved["sold"], "reloaded index differs"
print("market_value index: first %.1fs, reload from disk %.2fs" % (built, reloaded))

# 3. similar-listings index: same idea
t = time.time()
sim = comps.similar_index()
built = time.time() - t
assert diskcache.load("similar_index") is not None, "similar index was not saved"
comps._similar_cache.update(data=None, at=0.0)
t = time.time()
sim2 = comps.similar_index()
reloaded = time.time() - t
assert sim2["prices"] == sim["prices"] and sim2["urls"] == sim["urls"], "reloaded similar index differs"
print("similar index: first %.1fs, reload from disk %.2fs" % (built, reloaded))

# 4. the page
c = D.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
t = time.time()
r = c.get("/deals", headers={"X-GearScout-Test": "1"})
print("/deals first open here: %d in %.1fs" % (r.status_code, time.time() - t))
assert r.status_code == 200, r.status_code
print("OK test_deals_cold_291")
