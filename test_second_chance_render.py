"""Render test for the Second chance page (run inside the dashboard container)."""
import dashboard

client = dashboard.app.test_client()
with client.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}

r = client.get("/second-chance", headers=H)
assert r.status_code == 200, r.status_code
body = r.get_data(as_text=True)
assert "Second chance" in body
r2 = client.post("/listing/opened", data={"global_id": "x"}, headers=H)
assert r2.status_code == 204, r2.status_code
print("second chance page OK (%d bytes)" % len(body))
