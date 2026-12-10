"""Item 585: render /hunt with the Flask test client; print status and any change lines.
Run: docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/render_check_hunt_changes_585.py
"""
import re
import sys

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
import dashboard  # noqa: E402

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/hunt", headers={"X-GearScout-Test": "1"})
print("status", r.status_code)
html = r.get_data(as_text=True)
print(re.findall(r"\d+ new, \d+ gone, \d+ cut since you last opened", html))
