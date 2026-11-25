import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
h = {"X-GearScout-Test": "1"}
for p in ["/favorites", "/favorites?sort=cuts", "/", "/mics"]:
    r = c.get(p, headers=h)
    assert r.status_code == 200, (p, r.status_code)

orig = dashboard._deals_cut_count
for n, want in [(1, "1 of these was price-cut"), (3, "3 of these were price-cut")]:
    dashboard._deals_cut_count = lambda l, n=n: n
    html = c.get("/favorites", headers=h).get_data(as_text=True)
    assert want in html and "sort=cuts" in html, n
    html = c.get("/favorites?sort=cuts", headers=h).get_data(as_text=True)
    assert want in html and "twice or more (" not in html, n
dashboard._deals_cut_count = lambda l: 0
html = c.get("/favorites", headers=h).get_data(as_text=True)
assert "price-cut twice or more" not in html
dashboard._deals_cut_count = orig
print("ok")
