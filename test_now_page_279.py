import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}
bad = 0
for p in ("/", "/mics", "/deals", "/steals", "/health", "/now"):
    r = c.get(p, headers=H)
    print(p, r.status_code)
    bad += r.status_code != (302 if p == "/steals" else 200)  # Steals redirects to Deals by design
html = c.get("/now", headers=H).get_data(as_text=True)
cards = html.count('class="now-card"')
print("now cards:", cards)
if cards > 3:
    bad += 1
if cards == 0 and "Nothing hot and fresh" not in html:
    bad += 1
print("BAD:", bad, flush=True)
import os
os._exit(1 if bad else 0)  # background warm-up threads would keep the script alive
