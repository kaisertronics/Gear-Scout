"""Run: python test_hot_sanity.py  (item 421, Smokin' hot sanity cap)"""
from scrapers.hot_sanity import keep, filter_strip

nb = lambda t: None
wide = lambda t: (5621, 27812, 12)      # 4.9x
tight = lambda t: (1000, 1800, 12)
no = lambda l: False
yes = lambda l: True

mic = {"title": "AKG C12 Mid-50s", "price": "$6,495"}
cheap = {"title": "Neve 1073", "price": "$1,200"}

assert keep(mic, wide, no) is False, "wide comp range must drop"
assert keep(mic, tight, yes) is False, "over $2,500 + may be sold must drop"
assert keep(mic, tight, no) is True
assert keep(cheap, tight, yes) is True, "cheap + may be sold stays"
assert keep(cheap, nb, no) is True
assert keep(mic, lambda t: 1 / 0, no) is True, "errors keep the card"
print("ok")
