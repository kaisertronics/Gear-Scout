import sys
sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import private_floor

ads = [
    {"title": "Neumann U87 mic", "amount": 2400.0, "url": "u1", "source_name": "Craigslist", "first_seen": "2026-11-20T10:00:00"},
    {"title": "Neumann U87 mic", "amount": 1900.0, "url": "u2", "source_name": "Facebook", "posted_at": "2026-11-21T08:00:00"},
    {"title": "Neumann U87 mic", "amount": 900.0, "url": "", "source_name": "Facebook", "first_seen": "2026-11-21"},
    {"title": "Neumann U87 mic", "amount": None, "price": "", "url": "u3", "source_name": "eBay", "first_seen": "2026-11-21"},
    {"title": "Pair of Neumann U87 mics", "amount": 800.0, "url": "u4", "source_name": "Craigslist", "first_seen": "2026-11-21"},
    {"title": "Neumann U87 and Neumann U67", "amount": 700.0, "url": "u5", "source_name": "Craigslist", "first_seen": "2026-11-21"},
    {"title": "Neumann U87 Brand New", "amount": 1500.0, "url": "u6", "source_name": "Reverb", "description": "Brand New · boxed", "first_seen": "2026-11-21"},
]
r = private_floor.floor(ads)
assert r and r["amount"] == 1900.0 and r["url"] == "u2" and r["date"] == "2026-11-21", r
assert r["n"] == 2, r
assert private_floor.floor([]) is None
assert private_floor.floor(None) is None
assert private_floor.floor([ads[4]]) is None
print("private_floor OK", r)
