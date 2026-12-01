from scrapers import home_sample as h

ctx = {
    "hot": [{"url": "u1", "title": "Neve 1073", "price": 1500, "comp": {"ref": 2000, "pct": 25}}, {"url": "u2", "title": "SM7B", "price": None}],
    "new": [{"url": "u1", "title": "Neve 1073", "price": 1500}, {"url": "u3", "title": "LA-2A", "price": 900}],
    "new_stacks": [{"rows": [{"url": "u4", "title": "Rode NT1", "price": 100}]}],
    "other": "not a list", "empty": [],
}
cards = h._cards(ctx)
assert set(cards) == {"hot", "new", "new_stacks"}, cards
picked = h.sample(cards, 20)
assert [c["url"] for _, c in picked].count("u1") == 1, picked  # no repeats
assert len(picked) == 4, picked
assert len(h.sample(h._cards(ctx), 2)) == 2
s = h.line("hot", ctx["hot"][0], {"u1": 0}, {})
assert "25% under" in s and "$2,000" in s and "today" in s and "live" in s, s
s2 = h.line("hot", ctx["hot"][1], {}, {"u2": "sold or pending"})
assert "no price" in s2 and "SOLD/PENDING" in s2 and "age unknown" in s2, s2
print("PASS")
