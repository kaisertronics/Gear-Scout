"""Stored ads hold the price as text ("$1,499"). The per-piece notes and the freight line must read it.
Needs Flask (run inside the dashboard container on a copy): python tests/test_price_text_filters.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import dashboard  # noqa: E402

with dashboard.app.test_request_context("/", headers={"X-GearScout-Test": "1"}):
    assert dashboard._price_number("$1,499") == 1499.0
    assert dashboard._price_number(450) == 450.0
    assert dashboard._price_number(None) == 0.0
    assert dashboard._price_number("ask") == 0.0
    assert dashboard._qty_each({"title": "Lot of 3 SM57", "price": "$450"}) == "about $150 each"
    assert dashboard._pair_each({"title": "Pair of Shure SM57 microphones", "price": "$450", "description": ""})
    fq = dashboard._freight_quote({"title": "SSL 4000 G console 32 channel", "price": "$12,000",
                                   "description": "", "distance": 900})
    assert fq and "delivered" in fq, fq
print("ok")
