import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dashboard

c = dashboard.app.test_client()
H = {"X-GearScout-Test": "1"}
with c.session_transaction() as s:
    s["authenticated"] = True

# the helper never raises and returns at most 3 well-formed rows, cheapest first
for t in ("Neumann U87 Ai", "Neve 1073", "Shure SM7B", "zzz nothing here", ""):
    rows = dashboard._check_similar(t)
    assert isinstance(rows, list) and len(rows) <= 3, rows
    prices = [r["amount"] for r in rows]
    assert prices == sorted(prices), rows
    for r in rows:
        assert r["url"] and r["amount"] > 0, r

# a title with no known model gives nothing
assert dashboard._check_similar("zzz nothing here") == []

# the check result carries the list, and the page renders either way
res = dashboard._check_paste("Shure SM7B", "250", "")
assert isinstance(res["similar"], list)
r = c.post("/check", headers=H, data={"title": "Shure SM7B", "price": "250"})
assert r.status_code == 200 and b"Suggested offer" in r.data
print("ok")
