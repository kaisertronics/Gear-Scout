import re
import sys
sys.path.insert(0, "/tmp/gs")
import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for path in ("/favorites", "/favorites?stale=1"):
    r = c.get(path, headers={"X-GearScout-Test": "1"})
    html = r.get_data(as_text=True)
    m = re.search(r'<p class="muted">(Of your [^<]*)</p>', html)
    print(path, r.status_code, m.group(1) if m else "(no scoreboard line)")
