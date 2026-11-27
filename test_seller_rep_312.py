"""Item 312: seller reputation badge (helper + template render)."""
import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import seller_rep as sr

fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


check("pack ebay strings", sr.pack("99.8", 1200) == "99.8|1200")
check("label full", sr.label("99.8|1200") == "Seller 99.8% · 1,200 sales")
check("label one sale", sr.label("100|1") == "Seller 100% · 1 sale")
check("label count only", sr.label("|45") == "Seller 45 sales")
check("label percent only", sr.label("98.5|") == "Seller 98.5%")
check("none hides", sr.label(None) is None and sr.label("") is None and sr.label("junk") is None)
check("bad data not stored", sr.pack(None, None) is None and sr.pack("abc", "x") is None and sr.pack(150, -3) is None)
check("from_ebay", sr.from_ebay({"seller": {"username": "a", "feedbackPercentage": "99.8", "feedbackScore": 1200}}) == "99.8|1200")
check("from_ebay missing", sr.from_ebay({"seller": {"username": "a"}}) is None)
check("from_reverb missing", sr.from_reverb({"shop_name": "x"}) is None)

import dashboard
from flask import render_template_string

with dashboard.app.test_request_context("/"):
    t = "{% from '_listing_card.html' import listing_card %}{{ listing_card(l) }}"
    base = {"title": "Neumann U87", "url": "https://www.ebay.com/itm/1", "source_name": "eBay",
            "price": "$900", "global_id": "eBay::1", "age_days": 1.0, "age_known": True}
    ok_html = bad_html = ""
    try:
        ok_html = render_template_string(t, l=dict(base, seller_rep="99.8|1200"))
        bad_html = render_template_string(t, l=dict(base))
    except Exception as e:
        print("render error:", repr(e))
    check("card shows badge", "Seller 99.8% · 1,200 sales" in ok_html)
    check("card hides without data", bool(bad_html) and "Seller " not in bad_html)

print("FAILED: %s" % fails if fails else "ALL PASSED")
sys.exit(1 if fails else 0)
