from scrapers.home_new_filter import cap_cables

items = [{"id": i, "cable": i % 2 == 0} for i in range(12)]  # 6 cables: 0,2,4,6,8,10
kept, extra = cap_cables(items, lambda l: l["cable"], cap=2)
assert [l["id"] for l in extra] == [4, 6, 8, 10], extra
assert sum(1 for l in kept if l["cable"]) == 2
assert len(kept) + len(extra) == len(items)
assert [l["id"] for l in kept] == [0, 1, 2, 3, 5, 7, 9, 11]
k2, e2 = cap_cables(items[:3], lambda l: l["cable"], cap=2)
assert e2 == [] and len(k2) == 3
print("cap_cables ok")

import dashboard

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
h = {"X-GearScout-Test": "1"}
for u in ("/deals", "/deals?age=all&sort=discount", "/deals?age=3&price=500-2000"):
    r = c.get(u, headers=h)
    print(u, r.status_code)
    assert r.status_code == 200, u
print("ok")
