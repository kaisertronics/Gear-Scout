import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
h = {"X-GearScout-Test": "1"}
for p in ["/favorites", "/favorites?sort=same", "/", "/mics"]:
    r = c.get(p, headers=h)
    assert r.status_code == 200, (p, r.status_code)

orig = dashboard._deals_same_count
for n, want in [(1, "has not moved"), (3, "have not moved")]:
    dashboard._deals_same_count = lambda l, n=n: n
    html = c.get("/favorites", headers=h).get_data(as_text=True)
    assert want in html and "sort=same" in html, n
dashboard._deals_same_count = lambda l: 0
html = c.get("/favorites", headers=h).get_data(as_text=True)
assert "not moved in 14+" not in html
dashboard._deals_same_count = orig
print("ok")
