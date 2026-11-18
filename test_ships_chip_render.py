import re
import dashboard
from scrapers.ship_tag import ship_status

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}

# Capture every card the template renders so we can check each one's ship signal.
seen = []
orig = dashboard.render_template


def spy(name, **ctx):
    if name == "home.html":
        seen.append(ctx)
    return orig(name, **ctx)


dashboard.render_template = spy

r = c.get("/", headers=H)
print("default status", r.status_code)
assert r.status_code == 200
# The default page may come from the saved snapshot (made before the chip existed), so only note it.
print("chip on default page:", b"ships=1" in r.data)

r = c.get("/?ships=1", headers=H)
print("ships status", r.status_code)
assert r.status_code == 200
ctx = seen[-1]
assert ctx.get("ships_on") is True

bad = 0
total = 0
lists = ["new", "new_cables", "hot", "mislabeled", "quiet", "motivated", "clones", "maker_auctions", "local",
         "lots", "wanted_ads", "fixers", "mods", "preamp_lane", "gem_lane", "parts_radar", "windows"]
rows = []
for k in lists:
    rows += [(k, l) for l in ctx.get(k) or []]
for k in ("new_stacks", "local_stacks", "hot_stacks"):
    for s in ctx.get(k) or []:
        rows += [(k, l) for l in s.get("rows") or []]
for o in ctx.get("outboard") or []:
    rows += [("outboard", l) for l in o.get("rows") or []]
for k, l in rows:
    total += 1
    if ship_status(l.get("title"), l.get("description"), l.get("source_name")) != "ships":
        bad += 1
        print("NOT SHIPPING in", k, ":", l.get("title"))
print("cards checked", total, "non-shipping", bad)
assert bad == 0
print("OK")
