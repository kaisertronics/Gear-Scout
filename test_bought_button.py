import dashboard
from scrapers import flips

FAV = {"global_id": "t1", "url": "https://example.com/item/1", "title": "Test Neve 1073", "price": "$1,200",
       "source_name": "Craigslist", "description": "",
       "first_seen": "2026-11-09T00:00:00+00:00", "last_seen": "2026-11-09T00:00:00+00:00"}
state = {"bought": []}

dashboard.favorite_listings = lambda limit=300: [dict(FAV)]
flips.load = lambda: list(state["bought"])

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
h = {"X-GearScout-Test": "1"}

r = c.get("/favorites", headers=h)
assert r.status_code == 200, r.status_code
body = r.get_data(as_text=True)
assert "I bought this" in body and 'name="paid"' in body and 'value="favorites"' in body
assert "Your purchases" not in body

state["bought"] = [{"id": "x", "url": FAV["url"], "title": FAV["title"], "paid": 1000.0, "status": "bought",
                    "at": "2026-11-09T00:00:00+00:00"}]
body = c.get("/favorites", headers=h).get_data(as_text=True)
assert "Bought ✓ $1,000" in body and "Your purchases" in body and "/flips" in body
print("ok")
