import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/?sort=lowest", headers={"X-GearScout-Test": "1"})
print("status", r.status_code)
html = r.data.decode("utf-8", "ignore")
i = html.find("Huge Lot Of 27 Rupert")
print("lot title on page:", i >= 0)
if i >= 0:
    heads = [h for h in ("Local", "New", "Lots", "Smokin") if h in html[:i]]
    import re
    sec = re.findall(r"<h2[^>]*>(.*?)</h2>", html[:i], re.S)
    print("nearest section heading:", re.sub(r"<[^>]+>|\s+", " ", sec[-1]).strip()[:80] if sec else None)
