import os
from scrapers.home_new_filter import strip_filter, is_dead_title

bad = 0


def check(name, ok):
    global bad
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        bad += 1


vp88 = "Shure VP88 Stereo Condenser Microphone, UNTESTED, Parts Only"
for t in (vp88, "Neve 1073 for parts", "API 512c parts or repair", "Distressed preamp not working",
          "LA-2A doesn't work", "Broken Studer", "Dead Lexicon 480L"):
    check("dead title: " + t, is_dead_title(t))
for t in ("Shure VP88 Stereo Condenser Microphone, UNTESTED", "Neve 1073 as-is", "Tube mic needs tubes",
          "Neumann U87 mint", "Dead mint Telefunken", "Broken-in Vox amp"):
    check("normal title: " + t, not is_dead_title(t))

rows = [{"title": vp88}, {"title": "Shure VP88 Stereo Condenser Microphone, UNTESTED"},
        {"title": vp88, "favorite": True}]
for strip in ("new", "hot", "local"):
    out = strip_filter(rows, strip)
    check(strip + ": dead one dropped, normal + starred kept", len(out) == 2
          and not any(l["title"] == vp88 and not l.get("favorite") for l in out))
check("fixers strip keeps parts ads", len(strip_filter(rows, "fixers")) == 3)
check("parts_radar strip keeps parts ads", len(strip_filter(rows, "parts_radar")) == 3)

import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/", headers={"X-GearScout-Test": "1"})
print("/ ", r.status_code)
check("Home renders 200", r.status_code == 200)

print("BAD:", bad, flush=True)
os._exit(1 if bad else 0)
