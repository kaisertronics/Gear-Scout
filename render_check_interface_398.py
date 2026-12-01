import time
import sys
sys.path.insert(0, "/tmp/gs")
import dashboard
from scrapers import interface_stepup as IS

good = ["Universal Audio Apollo x8p Thunderbolt 3 interface", "UA Apollo x16 audio interface",
        "Apollo Twin X Duo", "RME Fireface UFX+ interface", "Apogee Symphony I/O Mk II",
        "Antelope Audio Orion 32", "Focusrite Red 8Pre", "Audient ID44", "MOTU 828es", "MOTU UltraLite mk5"]
bad = ["Apollo x8p power supply only", "Apollo x16 for parts not working", "Apollo x8 plugin license",
       "Lot of 2 RME Fireface UFX", "Wanted: Apollo x16", "Fender Telecaster guitar", "Neve 1073 preamp",
       "Apollo x8p rack ears", "Focusrite Scarlett 2i2"]
ok = True
for t in good:
    if not IS.is_stepup_title(t):
        ok = False
        print("SHOULD MATCH:", t)
for t in bad:
    if IS.is_stepup_title(t):
        ok = False
        print("SHOULD NOT MATCH:", t)
print("title filter:", "ok" if ok else "FAILED")

rows = [{"url": "a", "title": "Apollo x8p", "price": "$1000", "country": "US"},
        {"url": "b", "title": "Apollo x8p", "price": "$1500", "country": "US"},
        {"url": "c", "title": "Apollo x16 parts", "price": "$900", "country": "US"}]
out = IS.pick(rows, lambda t, d=None: 1600, lambda t: 5)
print("pick:", [(r["url"], r["lane"]["pct"]) for r in out])
assert [r["url"] for r in out] == ["a"], out
out = IS.pick(rows, lambda t, d=None: 1600, lambda t: 2)
assert out == [], out

cfg = dashboard.load_config_raw()
t = time.time()
found = IS.find(cfg)
print("find:", len(found), "rows in", round(time.time() - t, 2), "s")
for r in found:
    print(r["lane"], r.get("source_name"), r.get("title")[:70], r.get("price"))

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for i in range(2):
    t = time.time()
    resp = c.get("/", headers={"X-GearScout-Test": "1"})
    html = resp.get_data(as_text=True)
    print("GET /", resp.status_code, len(html), round(time.time() - t, 2), "s", "interface-stepup" in html)
    assert resp.status_code == 200
