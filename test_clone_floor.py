"""Clone floor test: fake sales rows -> floor; below tagged, above not, <5 sales no tag; then page renders."""
import sys

from scrapers import clone_floor as cf

sales = [("Warm Audio WA-87 mic", p) for p in (300, 320, 340, 360, 400, 450)]
sales += [("Warm Audio WA-47 bundle w/ Apollo", 50), ("Apollo Twin w/ Warm Audio WA-87", 40),
          ("Warm Audio WA-87 with Neumann case", 30)]
sales += [("Peluso 22 251", p) for p in (900, 1000, 1100, 1200)]  # only 4 sales
f = cf.floors_from_sales(sales)
print("floors:", f)
assert "Warm Audio" in f and 300 <= f["Warm Audio"] <= 340, f
assert "Peluso" not in f and "United" not in f

cf._cache.update(at=9e12, floors=f)
below = cf.clone_floor({"title": "Warm Audio WA-87 condenser", "price": "$250"})
above = cf.clone_floor({"title": "Warm Audio WA-87 condenser", "price": "$500"})
few = cf.clone_floor({"title": "Peluso 22 251", "price": "$100"})
other = cf.clone_floor({"title": "Neumann U87", "price": "$100"})
print(below, above, few, other, sep=" | ")
assert below and "Warm Audio" in below and "$" in below
assert above is None and few is None and other is None

import dashboard
app = dashboard.app
c = app.test_client()
with c.session_transaction() as s:
    s["authenticated"] = True
for url in ("/", "/deals", "/steals"):
    r = c.get(url, headers={"X-GearScout-Test": "1"}, follow_redirects=True)
    print(url, r.status_code)
    assert r.status_code == 200
print("OK")
sys.exit(0)
