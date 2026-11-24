import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/favorites", headers={"X-GearScout-Test": "1"})
print(r.status_code)
assert r.status_code == 200
print("OK")
