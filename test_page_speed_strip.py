"""Checks the Health page shows how long Home and Mics took to open."""
import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}

dashboard._render_times.clear()
r = c.get("/health", headers=H)
assert r.status_code == 200, r.status_code
assert b"Page speed: not measured yet" in r.data, "empty state missing"

for path in ("/", "/mics", "/health", "/deals", "/deals?min=50"):
    r = c.get(path, headers=H)
    assert r.status_code == 200, (path, r.status_code)
    if path == "/mics":
        assert "/" in dashboard._render_times and "/mics" in dashboard._render_times

r = c.get("/health", headers=H)
text = r.get_data(as_text=True)
assert "Page speed: Home took" in text and "Mics took" in text and "(last time opened)" in text, "line missing"
print("OK:", dashboard._page_speed_line())
