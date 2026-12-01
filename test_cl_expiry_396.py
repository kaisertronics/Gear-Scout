from scrapers.cl_expiry import expiry_note as e

cl = "Craigslist — Seattle"
assert e({"source_name": cl, "age_days": 5}) == "likely expires in 2 days"
assert e({"source_name": cl, "age_days": 3.2}) == "likely expires in 4 days"
assert e({"source_name": cl, "age_days": 6.5}) == "likely expires tomorrow"
assert e({"source_name": cl, "age_days": 7}) == "likely expires today"
assert e({"source_name": cl, "age_days": 1}) is None
assert e({"source_name": cl, "age_days": 9}) is None
assert e({"source_name": "eBay", "age_days": 5}) is None
assert e({"source_name": cl}) is None
assert e({}) is None
assert e(None) is None
print("OK")
