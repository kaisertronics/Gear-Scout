"""GET each main page through the Flask test client; all must be 200 (test header, no POSTs)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
bad = 0
for p in ("/", "/mics", "/deals", "/favorites", "/dashboard", "/starred-new"):
    t = time.time()
    r = c.get(p, headers={"X-GearScout-Test": "1"})
    print(p, r.status_code, round(time.time() - t, 1), "s")
    bad += r.status_code != 200
sys.exit(1 if bad else 0)
