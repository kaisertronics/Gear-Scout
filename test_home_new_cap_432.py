from scrapers.home_new_filter import over_new_cap, strip_filter


def ad(title, price, **kw):
    d = {"title": title, "price": price, "source_name": "Craigslist"}
    d.update(kw)
    return d


def kept(l):
    return l in strip_filter([l], "new")


r44 = ad("AEA R44CE ribbon microphone", "$3,050")
assert over_new_cap(r44) and not kept(r44)
a = ad("Neve 1073 preamp", "$2,777")
assert over_new_cap(a) and not kept(a)
b = ad("Neve 1073 preamp", "$2,400")
assert not over_new_cap(b) and kept(b)
c = ad("Neve 1073 preamp", "$3,000", comp={"pct": 55})
assert not over_new_cap(c) and kept(c)
d = ad("Neve 1073 preamp", "$3,000", favorite=True)
assert not over_new_cap(d) and kept(d)
e = ad("Neve 1073 preamp", None)
assert not over_new_cap(e) and kept(e)
f = ad("Neve 1073 preamp", "$2,400", shipping=200)
assert over_new_cap(f)
print("ok")
