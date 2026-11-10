import dashboard
from scrapers.ship_tag import ship_status

H = {"X-GearScout-Test": "1"}
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True

bad = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        bad.append(msg)


# the filter helper keeps only ads tagged Ships
ads = [
    {"title": "Neve 1073 preamp", "description": "Free shipping anywhere in the US", "source_name": "Craigslist"},
    {"title": "Neve 1073 preamp", "description": "Local pickup only, cash", "source_name": "Craigslist"},
]
kept = dashboard._only_ships(ads)
want = [a for a in ads if ship_status(a["title"], a["description"], a["source_name"]) == "ships"]
check(kept == want, "_only_ships keeps exactly the ads ship_status says ships (%d of %d)" % (len(kept), len(ads)))

for path in ("/deals", "/deals?ships=1", "/steals", "/steals?ships=1", "/", "/mics"):
    r = c.get(path, headers=H)
    body = r.get_data(as_text=True)
    check(r.status_code == 200, "%s -> %s" % (path, r.status_code))
    if path.startswith(("/deals", "/steals")):
        if "ships=1" in path:
            check("Show all" in body and "Showing only ads that say the seller will ship" in body,
                  path + " shows the count and a clear link")
        else:
            check("Ships-only" in body and "?" in body and "ships=1" in body, path + " offers the Ships-only link")

print("FAILED" if bad else "ALL PASSED")
raise SystemExit(1 if bad else 0)
