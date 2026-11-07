import sys
sys.path.insert(0, "/tmp/gs")
from scrapers import market_value as mv

# --- support helper with a faked index
mv._cache.update(at=10**12, idx={"a": (500, 3), "b": (500, 6), "c": (500, 3), "d": (500, 1)},
                 sold={"c": (450, 1)}, tiers={}, samples={"sold": {}, "asks": {}})
assert mv.support_for_key("a") == {"n": 3, "sold_n": 0, "thin": True}
assert mv.support_for_key("b")["thin"] is False          # enough ads
assert mv.support_for_key("c")["thin"] is False          # a sold price backs it
assert mv.support_for_key("d")["thin"] is True
assert mv.support_for_key("zzz") == {"n": 0, "sold_n": 0, "thin": False}   # unknown: not "thin"
assert mv.support_for_key(None)["thin"] is False

import dashboard
mv._cache.update(at=0.0, idx=None)  # let the real index rebuild for the page renders
# --- _thin_value only judges "Used market" comps
orig_key = mv._key
mv._key = lambda t: "a"
mv._cache.update(at=10**12, idx={"a": (500, 3)}, sold={}, tiers={}, samples={"sold": {}, "asks": {}})
assert dashboard._thin_value({"title": "x", "comp": {"label": "Used market"}}) is True
assert dashboard._thin_value({"title": "x", "comp": {"label": "New"}}) is False
assert dashboard._thin_value({"title": "x"}) is False
mv._cache.update(sold={"a": (400, 2)})
assert dashboard._thin_value({"title": "x", "comp": {"label": "Used market"}}) is False
mv._key = orig_key
mv._cache.update(at=0.0, idx=None)

# --- pages still render
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}
for path in ("/", "/mics"):
    r = c.get(path, headers=H)
    assert r.status_code == 200, (path, r.status_code)
print("thin comps OK")
