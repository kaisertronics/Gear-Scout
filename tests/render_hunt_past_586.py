import sys
sys.path.insert(0, "/tmp/gs")
import dashboard
dashboard.app.config["TESTING"] = True
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/hunt", headers={"X-GearScout-Test": "1"})
html = r.get_data(as_text=True)
print(r.status_code, "Past ads, not for sale now" in html, html.count("Past ads, not for sale now"))
i = html.find("Past ads, not for sale now")
print(html[i:i + 500] if i >= 0 else "none")
