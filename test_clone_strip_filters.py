"""Clone makers strip: the same show-time filters as Home New (retail-new, odd-gear)."""
from scrapers.retail_new import drop_retail_new
from scrapers.odd_gear import drop_odd_gear

none_val = lambda t, d=None: None
pp = lambda p: float(str(p).replace("$", "").replace(",", "")) if p else None


def retail(title, price="$300"):
    return {"title": title, "price": price, "source_name": "Reverb",
            "description": "Brand New · blah", "url": title}


store = [retail(t) for t in (
    "SE ELECTRONICS sE2300 Multi-Pattern Large Diaphragm Condenser Mic",
    "SE ELECTRONICS V BEAT Drum Mic", "SE ELECTRONICS DM1 DYNAMITE",
    "SE ELECTRONICS DM3 Dynamic Mic", "SE ELECTRONICS BL8 Mic", "SE ELECTRONICS DynaCaster Mic")]
outbox = {"title": "Elektron Outbox 8 Advanced Audio CV Output Device", "price": "$250",
          "source_name": "eBay", "description": "Used"}
used_se = {"title": "sE Electronics sE2200 mic", "price": "$150", "source_name": "Craigslist",
           "description": "Excellent"}
telex = {"title": "Elektron Outbox 8 CV", "wanted": ["outbox"], "price": "$250",
         "source_name": "eBay"}

strip = store + [outbox, used_se, telex]
out = drop_odd_gear(drop_retail_new(strip, none_val, pp), lambda l: bool(l.get("wanted")))
for s in store:
    assert s not in out, s["title"]
assert outbox not in out
assert used_se in out and telex in out
print("clone strip filters OK")
