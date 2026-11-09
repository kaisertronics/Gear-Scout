"""R1 MKII vs R1 from the same seller at the same price show as one card."""
from scrapers.reposts import collapse_cross_site


def ad(title, price, url, seller="vintagegear"):
    return {"title": title, "price": price, "url": url, "seller": seller}


# 1. Same seller, same price, MKII wording differs: one card
a = ad("Golden Age R1 MKII Ribbon Microphone 2010s - Champagne", "$349", "https://reverb.com/item/1")
b = ad("Golden Age Ribbon Microphone R1", "$349", "https://reverb.com/item/2")
out = collapse_cross_site([a, b])
assert len(out) == 1, out
assert len(out[0].get("other_links") or []) == 1

# Within 3% still collapses
c = ad("Golden Age Ribbon Microphone R1", "$355", "https://reverb.com/item/3")
assert len(collapse_cross_site([a, c])) == 1

# 2. MKII vs non-MKII at clearly different prices stay apart
d = ad("Golden Age Ribbon Microphone R1", "$279", "https://reverb.com/item/4")
out = collapse_cross_site([a, d])
assert len(out) == 2, out

# 3. Different sellers stay apart
e = ad("Golden Age Ribbon Microphone R1", "$349", "https://reverb.com/item/5", seller="someoneelse")
assert len(collapse_cross_site([a, e])) == 2

print("OK")
