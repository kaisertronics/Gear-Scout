from scrapers.taste_score import tag_taste_badges

stars = ["Neumann U87 Ai large diaphragm condenser microphone", "Neumann U87 mic"]
items = [
    {"title": "Neumann U87 Ai condenser microphone", "id": "a"},
    {"title": "Guitar stand folding black", "id": "b"},
]
out = tag_taste_badges(items, stars)
assert out[0].get("taste_badge") is True, out[0]
assert not out[1].get("taste_badge"), out[1]
assert "taste_badge" not in items[0], "must not mutate the original dicts"
assert len(out) == 2
assert tag_taste_badges(items, []) == items  # no stars: nothing tagged

import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200, r.status_code
print("test_taste_badge OK")
