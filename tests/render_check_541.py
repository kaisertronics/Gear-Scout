import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for i in range(8):
    r = c.get("/health", headers={"X-GearScout-Test": "1"})
    body = r.get_data(as_text=True)
    print(i, r.status_code, "Tracking works" in body, "Tracking looks broken" in body)
    if "Tracking" in body and "push" in body and ("Tracking works" in body or "Tracking looks broken" in body):
        break
    time.sleep(2)
