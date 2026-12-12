"""Render Home, Deals, Mics with the copied templates; report status and whether the why line shows.
Run: docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/render_why_cheap_601.py
"""
import sys

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
import dashboard  # noqa: E402

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for p in ["/", "/mics", "/deals"]:
    r = c.get(p, headers={"X-GearScout-Test": "1"})
    body = r.get_data(as_text=True)
    print(p, r.status_code, "why lines:", body.count("why-cheap"))
