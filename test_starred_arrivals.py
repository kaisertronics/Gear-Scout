import dashboard
from scrapers import starred_arrivals as sa

# Pure logic: top brands from titles.
b = sa.top_brands(["Neumann U87 Ai", "Neumann TLM 103", "Shure SM7B", "random thing"])
print("brands", b)
assert b and b[0][0].lower().startswith("neumann") and b[0][1] == 2

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
h = {"X-GearScout-Test": "1"}
for u in ("/starred-new", "/", "/mics"):
    r = c.get(u, headers=h)
    print(u, r.status_code)
    assert r.status_code == 200, u
body = c.get("/starred-new", headers=h).get_data(as_text=True)
assert "starred brands" in body
assert ("Nothing new" in body or "haven't starred" in body or "don't point" in body
        or "listing-card" in body)
res = sa.arrivals(lambda items: dashboard._sf(items, "feed"))
print("stars", res["stars"], "brands", res["brands"], "items", len(res["items"]))
print("ok")
