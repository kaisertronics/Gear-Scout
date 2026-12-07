import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/meetup?sort=cuts", headers={"X-GearScout-Test": "1"})
print(r.status_code)
t = r.get_data(as_text=True)
print("new ad" in t and "last 24 hours" in t)
