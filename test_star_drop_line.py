from scrapers import star_drop as S

h = [("2026-11-01T00:00:00+00:00", 1200.0), ("2026-11-05T00:00:00+00:00", 1080.0)]
t = S.line({"price": "$1,080"}, h)
assert t == "Down $120 (10%) since it was first listed", t
t = S.line({"price": "$1,080", "starred_at": "2026-11-02T00:00:00+00:00"}, h)
assert t == "Down $120 (10%) since you starred it", t
# starred after the drop: nothing
assert S.line({"price": "$1,080", "starred_at": "2026-11-07T00:00:00+00:00"}, h) == ""
# no drop / no data
assert S.line({"price": "$1,200"}, [("a", 1200.0)]) == ""
assert S.line({"price": "$900"}, []) == ""
assert S.line({"price": "$1,300"}, h) == ""
assert S.lines_for([{"global_id": "x", "price": "$1,080"}], {"x": h}) == {"x": "Down $120 (10%) since it was first listed"}

import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for u in ("/", "/mics", "/favorites", "/deals", "/deals?min=50"):
    r = c.get(u, headers={"X-GearScout-Test": "1"})
    print(u, r.status_code)
    assert r.status_code == 200, u
print("ok")
