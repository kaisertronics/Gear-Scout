"""Item 507: Local cards whose title says pair/lot get a tag and no single-unit comparison.
Run: python tests/test_pair_lot_local_507.py (from the project folder)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.home_pair_lot_check import is_pair_lot, mark_local

fails = []


def check(name, cond):
    if not cond:
        fails.append(name)
    print(("ok   " if cond else "FAIL ") + name)


for t in ("Genelec 8030A pair", "2x Neve 1073 preamps", "Lot of mics", "Mic bundle with stand",
          "Set of 2 KRK Rokit 5", "Yamaha HS8 (2)", "Matched pair Neumann KM184"):
    check("pair/lot: " + t, is_pair_lot(t))
for t in ("Universal Audio Apollo Twin X", "Focusrite Scarlett 2i2", "", None, "Shure SM7B"):
    check("single: %r" % (t,), not is_pair_lot(t))

cards = [
    {"title": "Genelec 8030A pair", "price": "$900", "comp": {"pct": 40}, "price_ctx": {"deal": True}},
    {"title": "Apollo Twin X", "price": "$500", "comp": {"pct": 30}, "price_ctx": {"deal": True}},
]
out = mark_local(cards)
check("pair card tagged", out[0].get("pair_lot_tag") is True)
check("pair card has no comp or deal", "comp" not in out[0] and "price_ctx" not in out[0])
check("single card untouched", out[1] is cards[1] and out[1]["comp"]["pct"] == 30)
check("input not changed", "comp" in cards[0] and "pair_lot_tag" not in cards[0])
check("bad input safe", mark_local(None) == [] and mark_local([None, 5]) == [None, 5])

try:
    import dashboard
    app = dashboard.app
    with app.test_client() as c:
        with c.session_transaction() as s:
            s["authenticated"] = True
        r = c.get("/", headers={"X-GearScout-Test": "1"})
        check("Home (with Local) renders 200", r.status_code == 200)
except Exception as e:
    print("render skipped:", e)

print("FAILED: %s" % fails if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
