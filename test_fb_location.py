from scrapers.sold_check import fb_location, fb_listed_at

assert fb_location("Title\nListed 3 days ago in Portland, OR\nMore") == "Portland, OR"
assert fb_location("Listed about 2 weeks ago in st. louis, mo") == "St. Louis, MO"
assert fb_location("Seller\nSeattle, WA\nMessage seller") == "Seattle, WA"
assert fb_location("Seller\nMessage seller\nSend message") is None
assert fb_location("Seller\nSpringfield, ZZ\n") is None
assert fb_location("Listed 3 days ago in Toronto, ON") is None
assert fb_location("") is None
assert fb_location("x" * 3100 + "\nPortland, OR\n") is None
assert fb_listed_at("Listed 3 days ago in Portland, OR") is not None
assert fb_listed_at("nothing here") is None
print("ok")
