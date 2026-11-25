import sys
sys.path.insert(0, ".")
from scrapers import pickup_cash as P

L = [
    {"source": "Facebook Marketplace", "price": "$1,200"},
    {"source": "Craigslist — Austin", "price": 300},
    {"source": "Reverb", "price": 999},
    {"source": "FB Marketplace", "price": None},
    {"source": "Craigslist", "price": "free"},
]
assert P.cash_total(L) == 1500, P.cash_total(L)
assert P.line(L) == "Cash to bring if you see them all: $1,500"
assert P.line([]) == "" and P.line(None) == ""
assert P.line([{"source": "Reverb", "price": 500}]) == ""
assert P.line([{"source": "Craigslist", "price": 0}]) == ""

import dashboard
c = dashboard.app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
r = c.get("/favorites", headers={"X-GearScout-Test": "1"})
assert r.status_code == 200, r.status_code
print("OK favorites 200; cash line shown:", b"Cash to bring" in r.data)
