"""Item 359: /telex first open after a restart is instant (saved copy), warm path still 200.
Run in the dashboard container: python /tmp/gs/test_telex_359.py"""
import time, sys
sys.path.insert(0, "/tmp/gs")
import dashboard as D

c = D.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
H = {"X-GearScout-Test": "1"}

assert D._page_file("telex").name == "telex_snapshot.html"
assert "telex" in D._page_warm
assert "_page_save(\"telex\"" in open("/tmp/gs/dashboard.py").read()

t = time.time()
r = c.get("/telex", headers=H)
cold = time.time() - t
print("cold /telex", r.status_code, "%.1fs" % cold, len(r.data), "saved-copy note:", b"Showing this page from" in r.data)
assert r.status_code == 200

if not D._page_file("telex").exists():
    print("no saved copy yet (first ever build waited for the render)")

t = time.time()
r = c.get("/telex?sort=cheap", headers=H)
print("sort=cheap", r.status_code, "%.1fs" % (time.time() - t))
assert r.status_code == 200

# cut-streak prefetch gives same labels as the per-card path
items = D._feed_items(D.load_config_raw())[:50]
D._CUT_CACHE.clear()
one = [D._cut_streak(l) for l in items]
D._CUT_CACHE.clear()
D._cut_prefetch(items)
two = [D._cut_streak(l) for l in items]
assert one == two
print("cut-streak labels identical:", len(items))
print("OK")
