import dashboard

app = dashboard.app
app.config["TESTING"] = True
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/mics?t=1", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200, r.status_code
html = r.get_data(as_text=True)
if 'id="deals"' in html and "listing-card" in html.split('id="deals"', 1)[1].split('id="proposals"', 1)[0]:
    assert "/verdict?id=" in html, "deals exist but no Verdict link"
    print("OK: deals present, Verdict link found")
else:
    print("OK: 200, no deals right now (link not checkable)")
