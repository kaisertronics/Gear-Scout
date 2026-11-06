from scrapers.saved_changes import changes

chips = {"u1": {"was": 500, "date": "Oct 3"}}
ls = [
    {"title": "A", "url": "u1", "price": "$400"},
    {"title": "B", "url": "u2", "price": "$300", "previous_price": "$350"},
    {"title": "C", "url": "u3", "price": "$300", "sold": True},
    {"title": "D", "url": "u4", "price": "$300", "pending": True},
    {"title": "E", "url": "u5", "price": "$300"},
    {"title": "F", "url": "u6", "price": "$400", "previous_price": "$350"},
]
out = changes(ls, lambda u: chips.get(u))
notes = {r["title"]: r["note"] for r in out}
assert notes["A"] == "Relisted cheaper: was $500 (Oct 3)", notes
assert notes["B"] == "Price dropped from $350", notes
assert notes["C"] == "Sold / removed"
assert notes["D"] == "Sale pending"
assert "E" not in notes and "F" not in notes
assert changes([], lambda u: None) == []
assert changes(None, lambda u: None) == []
assert changes([{"title": "X"}], lambda u: 1 / 0) == []
print("ok")
