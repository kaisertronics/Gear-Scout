import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dashboard

c = dashboard.app.test_client()
H = {"X-GearScout-Test": "1"}
with c.session_transaction() as s:
    s["authenticated"] = True

r = c.get("/trip", headers=H)
assert r.status_code == 200, r.status_code
assert b"@media print" in r.data and b"Print trip sheet" in r.data

# an error inside the data path shows the empty message, never a 500
assert dashboard._trip_map_query("Renton", "98101") == "Renton near 98101"
assert dashboard._trip_map_query("Renton 98055", "98101") == "Renton 98055"
assert dashboard._trip_map_query("", "98101") == ""
orig = dashboard._trip_rows
dashboard._trip_rows = lambda *a, **k: 1 / 0
dashboard._TRIP_CACHE.clear()
try:
    r = c.get("/trip", headers=H)
    assert r.status_code == 200 and b"No fresh local ads right now" in r.data
finally:
    dashboard._trip_rows = orig
print("ok")
