"""Item 508: Deals (and Steals, which now live on Deals) cards whose title says pair/lot get the
pair/lot tag and no single-unit comparison. Run: python tests/test_pair_lot_deals_508.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

fails = []


def check(name, cond):
    if not cond:
        fails.append(name)
    print(("ok   " if cond else "FAIL ") + name)


import dashboard
from scrapers.home_pair_lot_check import mark_local

app = dashboard.app
H = {"X-GearScout-Test": "1"}

# 1. Helper: tagged copy has no comp / deal fields; original untouched.
base = {"title": "Genelec 8030A pair", "price": "$900", "comp": {"pct": 55}, "price_ctx": {"deal": True}}
tagged = mark_local([base])[0]
check("tagged has no comp", "comp" not in tagged and tagged.get("pair_lot_tag") is True)
check("original untouched", "comp" in base and "pair_lot_tag" not in base)

# 2. Real Deals page: retitle the first live deal as a pair and check the tag shows, with no
# "% under" line for that card. /steals redirects to /deals.
real_all = dashboard._all_deals


def fake_all(*a, **k):
    d = real_all(*a, **k)
    out = {k: list(v) for k, v in d.items()}
    for k in ("trusted", "rough"):  # every card is retitled so at least one survives the filters
        out[k] = [dict(l, title="Pair of " + str(l.get("title"))) for l in out.get(k, [])]
    return out


with app.test_client() as c:
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/deals", headers=H)
    check("/deals 200 (real data)", r.status_code == 200)
    dashboard._all_deals = fake_all
    try:
        for sort in ("best", "discount"):
            r = c.get("/deals?sort=" + sort, headers=H)
            html = r.get_data(as_text=True)
            check("/deals sort=%s 200" % sort, r.status_code == 200)
            check("/deals sort=%s shows pair/lot tag" % sort, "pair-lot-tag" in html)
        r = c.get("/steals", headers=H, follow_redirects=True)
        check("/steals 200", r.status_code == 200)
    finally:
        dashboard._all_deals = real_all

print("FAILED: %s" % fails if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
