import sys
sys.path.insert(0, "/tmp/gs")
import dashboard
app = dashboard.app
app.config["TESTING"] = True
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for path in ("/", "/deals", "/steals", "/telex"):
    r = c.get(path, headers={"X-GearScout-Test": "1"})
    body = r.get_data(as_text=True)
    print(path, r.status_code, len(body), "pair: compared" in body, "Traceback" in body)
