"""Item 331: /deals right after a restart shows the saved copy (or a 'still loading' page)
while the list builds in the background. Run inside the dashboard container copy:
docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/test_deals_startup_331.py"""
import sys
import time

import dashboard as D

H = {"X-GearScout-Test": "1"}
fails = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


started = []
D._deals_boot_start = lambda: started.append(1)
D._deals_render = lambda: "REAL-RENDER"
c = D.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True

# 1. just restarted, nothing saved: placeholder, build kicked off
D._page_warm["deals"].clear()
D._started_at = time.time()
D._page_saved = lambda name: None
r = c.get("/deals", headers=H)
check("placeholder when nothing saved", r.status_code == 200 and b"still loading" in r.data and b"refresh" in r.data)
check("placeholder starts background build", len(started) == 1)

# 2. saved copy exists: served instantly
D._page_saved = lambda name: "SAVED-COPY" if name == "deals" else None
r = c.get("/deals", headers=H)
check("saved copy served", r.data == b"SAVED-COPY")

# 3. filtered view renders for real
r = c.get("/deals?age=3", headers=H)
check("filtered view renders for real", r.data == b"REAL-RENDER")

# 4. warm-up request renders for real
r = c.get("/deals", headers={"X-Warm": "1"})
check("warm-up request renders for real", r.data == b"REAL-RENDER")

# 5. once ready, normal render
D._page_warm["deals"].set()
r = c.get("/deals", headers=H)
check("normal render once ready", r.data == b"REAL-RENDER")

# 6. long after start, normal render even if not ready
D._page_warm["deals"].clear()
D._started_at = time.time() - D.PAGE_SNAPSHOT_WINDOW - 5
r = c.get("/deals", headers=H)
check("normal render after start-up window", r.data == b"REAL-RENDER")

# 7. prewarm saves the page and marks it ready
saved = []
D._page_warm["deals"].clear()
D._all_deals = lambda background=False: {}
D._page_save = lambda name, path, render: (saved.append(name), D._page_warm[name].set())
D._deals_prewarm()
check("prewarm saves deals page", saved == ["deals"] and D._page_warm["deals"].is_set())

print("ALL OK" if not fails else "FAILED: %s" % fails)
sys.exit(1 if fails else 0)
