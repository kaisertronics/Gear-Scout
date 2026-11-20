"""Sold-floor for any maker: 8+ sales -> floor; 7 -> none; bundle card -> none; Peluso still works."""
import sys

from scrapers import clone_floor as cf

sales = [("Universal Audio LA-610 preamp", p) for p in (600, 650, 700, 720, 750, 800, 850, 900)]  # 8
sales += [("Chandler TG2 preamp", p) for p in (500, 520, 540, 560, 580, 600, 620)]  # 7
sales += [("Vintage Neve 1073 pair", 100)] * 3
sales += [("Peluso 22 251", p) for p in (900, 1000, 1100, 1200, 1300)]  # 5 clone sales
f = cf.floors_from_sales(sales)
f.update(cf.sold_floors_any(sales))
print("floors:", f)
assert "Universal" in f and 600 <= f["Universal"] <= 700, f
assert "Chandler" not in f
assert "Peluso" in f

cf._cache.update(at=9e12, floors=f)
cheap = cf.clone_floor({"title": "Universal Audio 1176 compressor", "price": "$300"})
fine = cf.clone_floor({"title": "Universal Audio 1176 compressor", "price": "$900"})
seven = cf.clone_floor({"title": "Chandler Germanium comp", "price": "$100"})
bundle = cf.clone_floor({"title": "Universal Audio LA-610 pair", "price": "$300"})
bundle2 = cf.clone_floor({"title": "Universal Audio 610 w/ case", "price": "$300"})
peluso = cf.clone_floor({"title": "Peluso 22 251 mic", "price": "$500"})
print(cheap, fine, seven, bundle, bundle2, peluso, sep=" | ")
assert cheap and "Universal" in cheap
assert fine is None and seven is None and bundle is None and bundle2 is None
assert peluso and "Peluso" in peluso
print("OK")
sys.exit(0)
