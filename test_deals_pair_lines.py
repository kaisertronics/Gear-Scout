"""Deals page pair ads: the 'real price' (shipping) line must compare the whole
pair with the pair value, so it agrees with the percent-under line."""
import re
import sys

from scrapers import market_value
from scrapers.shipping_check import check, label, used_for_total

fails = []


def expect(ok, msg):
    print(("ok   " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


# (title, total ask for the pair, shipping, per-piece used value)
CASES = [
    ("Pair of Mojave MA-200", 1100, 60, 1000),
    ("Avantone CLA-10A pair", 700, 50, 450),
]
for title, price, ship, unit in CASES:
    # Old behaviour compared the pair total with one piece's value.
    old = label(check(price, ship, unit))
    uv = used_for_total(title, None, price, unit)
    new = label(check(price, ship, uv))
    pv, _ = market_value.pair_value(title)
    print(title, "| old:", old, "| new:", new, "| compare value:", uv)
    expect(uv >= unit * 2 or (pv and uv == pv), f"{title}: compared with pair value, not one piece")
    m = re.search(r"(\d+)% (under|over)", new or "")
    # A pair priced under 2 x the piece value must not read as 'over used value'.
    expect(m is not None and m.group(2) == "under", f"{title}: real-price line says under ({new})")
    # Singles are untouched.
    expect(used_for_total("Mojave MA-200", None, price, unit) == unit, "single ad unchanged")

# Deals page renders and every pair card's lines agree.
try:
    import dashboard
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/deals", headers={"X-GearScout-Test": "1"})
    expect(r.status_code == 200, "GET /deals is 200")
    html = r.get_data(as_text=True)
    bad = 0
    for card in html.split('class="listing-card')[1:]:
        if re.search(r"\bpair\b|\bset of 2\b", card[:1500], re.I):
            unders = re.findall(r"(\d+)% under", card)
            overs = re.findall(r"(\d+)% over used value", card)
            if unders and overs:
                bad += 1
    expect(bad == 0, "no pair card shows both 'under' and 'over used value'")
except Exception as e:
    expect(False, f"page render raised {e!r}")

print("FAILED" if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
