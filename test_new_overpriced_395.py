from scrapers.new_overpriced import drop_far_over_comp

USED = {"n": 5, "v": 3800}


def fake(l):
    return (USED["v"], USED["n"])


def ad(**kw):
    d = {"title": "Matched Pair Sony C-48", "price": "$8,300", "shipping": 164, "url": "u"}
    d.update(kw)
    return d


# dropped: $8,464 delivered vs $3,800 (123% over), 5 comps
assert drop_far_over_comp([ad()], fake) == []
# kept: under the 60% threshold ($5,000 vs 3800 = 31% over)
assert len(drop_far_over_comp([ad(price="$4,900", shipping=100)], fake)) == 1
# kept: under $2,000 delivered
assert len(drop_far_over_comp([ad(price="$1,500", shipping=0)], lambda l: (500, 5))) == 1
# kept: favorite
assert len(drop_far_over_comp([ad(favorite=True)], fake)) == 1
# kept: auction
assert len(drop_far_over_comp([ad(is_auction=True)], fake)) == 1
# kept: missing comp
assert len(drop_far_over_comp([ad()], lambda l: (None, 0))) == 1
# kept: too few comps
assert len(drop_far_over_comp([ad()], lambda l: (3800, 2))) == 1
# kept: missing price
assert len(drop_far_over_comp([ad(price=None)], fake)) == 1
print("OK")
