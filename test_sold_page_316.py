import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for path in ("/favorites", "/favorites?stale=1"):
    r = c.get(path, headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200, (path, r.status_code)
    print(path, r.status_code, b"Sold or removed" in r.data)
