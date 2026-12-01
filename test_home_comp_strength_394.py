from scrapers import home_comp_strength as h

comps = {"A": None, "B": {"est": True}, "C": {"est": False}, "D": {"est": False}, "E": None}
sales = {"C": 1, "D": 5}
cards = [{"title": t, "url": "http://x/" + t} for t in "ABCDE"]
cards += [{"title": "A", "url": "http://x/A"}, None, 5, {"title": ""}, {"title": None}]  # dupe + junk ignored
r = h.classify(cards, lambda c: comps[c["title"]], lambda c: sales.get(c["title"], 0))
assert r["total"] == 5, r
assert r["none"] == {"count": 2, "examples": ["A", "E"]}, r
assert r["estimate"] == {"count": 1, "examples": ["B"]}, r
assert r["few_sales"] == {"count": 1, "examples": ["C"]}, r

many = [{"title": "T%d" % i, "url": "u%d" % i} for i in range(20)]
r = h.classify(many, lambda c: None, lambda c: 0)
assert r["none"]["count"] == 20 and len(r["none"]["examples"]) == 8

r = h.classify([{"title": "Z"}], lambda c: 1 / 0, lambda c: 0)
assert r["none"]["count"] == 1
r = h.classify([{"title": "Z"}], lambda c: {"est": False}, lambda c: 1 / 0)
assert r["few_sales"]["count"] == 1
r = h.classify(None, None, None)
assert r["total"] == 0
print("PASS")
