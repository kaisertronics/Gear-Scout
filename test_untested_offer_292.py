from scrapers.untested_tag import offer_hint

h = offer_hint({"title": "Neve preamp untested", "price": 1000})
assert h and "$850" in h, h
assert offer_hint({"title": "Neve preamp untested", "price": 200}) is None
assert offer_hint({"title": "Neve preamp works great", "price": 1000}) is None
assert offer_hint({"title": "Neve preamp untested"}) is None
assert offer_hint({"title": "Neve preamp untested", "price": None}) is None
print("ok")
