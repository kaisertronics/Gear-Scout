import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE) if os.path.basename(HERE) == "tests" else HERE
for p in (ROOT, os.getcwd()):
    if p not in sys.path:
        sys.path.insert(0, p)

cands = [os.path.join(ROOT, "static", "manifest.webmanifest"),
         os.path.join(os.getcwd(), "static", "manifest.webmanifest")]
path = next(c for c in cands if os.path.exists(c))
with open(path) as f:
    manifest = json.load(f)

for key in ("name", "short_name", "start_url", "scope", "display", "icons", "share_target"):
    assert key in manifest, "missing key " + key
shortcuts = manifest.get("shortcuts")
assert shortcuts and len(shortcuts) >= 3, "shortcuts missing"

import dashboard

client = dashboard.app.test_client()
with client.session_transaction() as s:
    s["authenticated"] = True
for sc in shortcuts:
    assert sc["name"] and sc["url"].startswith("/"), sc
    r = client.get(sc["url"], headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200, (sc["url"], r.status_code)
    print("ok", sc["url"], r.status_code)
print("PASS")
