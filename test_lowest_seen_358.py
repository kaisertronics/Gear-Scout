"""Telex "lowest seen $X" note (item 358). Run in the container: python test_lowest_seen_358.py"""
import sys

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers.lowest_seen import note_for

ok = True


def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    ok = ok and cond


items = [{"global_id": "a", "price": "$900"}, {"global_id": "b", "price": "$1,200"}]
# lowest ever 700 differs from cheapest now 900
n = note_for(items, {"a": [("1", 1000.0), ("2", 900.0)], "b": [("1", 700.0)]})
check("shows when lowest differs", n == {"lowest": 700.0, "now": 900.0})
# only one stored price
check("hidden with 1 price", note_for(items, {"a": [("1", 900.0)]}) is None)
check("hidden with no history", note_for(items, {}) is None)
# lowest equals current lowest ask
check("hidden when same as now", note_for(items, {"a": [("1", 1000.0), ("2", 900.0)]}) is None)
check("empty items", note_for([], {"a": [("1", 5.0), ("2", 6.0)]}) is None)

try:
    import dashboard
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/telex", headers={"X-GearScout-Test": "1"})
    check("/telex renders 200", r.status_code == 200)
except Exception as e:
    check("/telex renders 200 (%r)" % e, False)

print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
