from scrapers.retail_new import drop_retail_new

none_val = lambda t, d=None: None
pp = lambda p: float(str(p).replace("$", "").replace(",", "")) if p else None


def rv(title, price="$300", cond="Brand New"):
    return {"title": title, "price": price, "source_name": "Reverb",
            "description": cond + " · blah", "url": title}


def keep(l, vf=none_val):
    return bool(drop_retail_new([l], vf, pp))


assert not keep(rv("SE ELECTRONICS sE2300 Multi-Pattern Large Diaphragm Condenser Mic with..."))
assert not keep(rv("SE ELECTRONICS V BEAT Drum Mic"))
assert not keep(rv("sE Electronics DM2 TNT ..."))
assert keep(rv("sE Electronics sE2200 Mic", cond="Excellent"))
assert keep({"title": "Neumann U87 NEW in box $1500", "price": "$1500", "source_name": "Facebook Marketplace"})
assert keep(rv("sE2300 Mic", price="$700"), lambda t, d=None: 1000)
assert not keep(rv("sE2300 Mic", price="$900"), lambda t, d=None: 1000)
assert keep(dict(rv("sE2300 Mic"), favorite=True))
assert keep(dict(rv("sE2300 Mic"), mic=True))
assert not keep({"title": "Shure SM7B sealed", "price": "$400", "source_name": "eBay"})
assert keep({"title": "Neumann U87 Like New condition", "price": "$1500", "source_name": "eBay"})
assert keep({"title": "Manley Voxbox almost new", "price": "$1500", "source_name": "eBay"})
assert not keep({"title": "Shure SM7B Brand New", "price": "$400", "source_name": "eBay"})
assert drop_retail_new([{"title": None}], lambda *a: 1 / 0, pp)
print("OK")
