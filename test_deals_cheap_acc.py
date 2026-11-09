"""Deals: cheap cables (used value under $150) fold into the 'more cables' card; a $400 strip stays."""
import dashboard
from scrapers.home_new_filter import cap_cables

c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for p in ("/deals", "/deals?sort=discount", "/deals?age=old"):
    assert c.get(p, headers={"X-GearScout-Test": "1"}).status_code == 200, p

items = [{"title": "Hosa DTP-805 snake", "comp": {"ref": "$109"}}, {"title": "Neve channel strip", "comp": {"ref": "$400"}}]
kept, extra = cap_cables(items, lambda l: "snake" in l["title"], cap=0)
assert [x["title"] for x in kept] == ["Neve channel strip"] and len(extra) == 1
print("ok")
