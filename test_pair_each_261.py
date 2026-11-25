import dashboard

f = dashboard._pair_each

r = f({"title": "Matched pair Neumann KM184", "price": 800, "description": ""})
assert r and r.startswith("for all 2") and "each" in r, r
print("pair:", r)

assert f({"title": "Matched pair KM184 $400 each", "price": 400, "description": ""}) is None
assert f({"title": "Matched pair KM184", "price": 400, "description": "price is per mic"}) is None
assert f({"title": "Neumann U87", "price": 800, "description": ""}) is None
assert f({"title": "Matched pair KM184", "price": None, "description": ""}) is None
assert f({"title": "Matched pair KM184", "price": 0, "description": ""}) is None
assert f(None) is None
assert f({"title": "Set of 2 SM57", "price": 200}) is not None

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
resp = c.get("/", headers={"X-GearScout-Test": "1"})
assert resp.status_code == 200, resp.status_code
print("OK")
