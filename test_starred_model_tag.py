import sys
sys.path.insert(0, "/tmp/gs")
from scrapers import taste_score as ts

fake = lambda t: {"neve 1073": "neve1073", "api 512c": "api512c"}.get((t or "").lower().split(" - ")[0])
keys = frozenset({"neve1073"})
items = [
    {"title": "Neve 1073 - preamp", "id": 1},
    {"title": "Neve 1073 - starred itself", "id": 2, "favorite": 1},
    {"title": "API 512c - other", "id": 3},
    {"title": None, "id": 4},
]
out = ts.tag_starred_model(items, keys=keys, key_of=fake)
assert [x["id"] for x in out] == [1, 2, 3, 4]
assert out[0].get("starred_model") is True
assert not out[1].get("starred_model")
assert not out[2].get("starred_model")
assert not out[3].get("starred_model")
assert "starred_model" not in items[0]  # originals untouched
# empty keys -> unchanged list
assert ts.tag_starred_model(items, keys=frozenset(), key_of=fake) is items
# key function blowing up -> items still come back
def boom(t):
    raise RuntimeError("x")
assert [x["id"] for x in ts.tag_starred_model(items, keys=keys, key_of=boom)] == [1, 2, 3, 4]
# bad input -> unchanged
assert ts.tag_starred_model(None, keys=keys) is None

# real model_key path with injected star titles (no DB)
ts._cache.update(at=9e18, titles=["Neve 1073 preamp"])
ts._keys_cache.update(at=0.0, keys=frozenset())
ks = ts.starred_model_keys()
print("keys", ks)
res = ts.tag_starred_model([{"title": "Neve 1073 module rack"}, {"title": "Shure SM7B"}], keys=ks)
print([bool(x.get("starred_model")) for x in res])

# template render
import dashboard
from flask import render_template_string
with dashboard.app.test_request_context("/"):
    a = render_template_string("{% from '_listing_card.html' import listing_card %}{{ listing_card(l) }}", l={"title": "x", "age_days": None, "starred_model": True, "taste_badge": True})
    assert "You starred this model before" in a and "looks like your stars" not in a
    b = render_template_string("{% from '_listing_card.html' import listing_card %}{{ listing_card(l) }}", l={"title": "x", "age_days": None, "taste_badge": True})
    assert "looks like your stars" in b and "You starred this model before" not in b
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
print("home", r.status_code)
assert r.status_code == 200
print("OK")
