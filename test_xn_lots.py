from scrapers.enrich import quantity

cases = [
    ("Great River Harrison 32C EQ (x2)", 2),
    ("Chandler TG2-500 (x2)", 2),
    ("dbx 560A (x3)", 3),
    ("dbx 560A ( x 3 )", 3),
    ("API 550A (2x)", 2),
    ("Universal Audio Apollo x8", 1),
    ("Lindell 17X", 1),
    ("Focusrite 2x2 interface", 1),
    ("Audio 16x16 interface", 1),
    ("Neve 1073 (2)", 2),
    ("Neumann U87", 1),
]
for title, want in cases:
    got = quantity(title)
    assert got == want, (title, got, want)
print("ok", len(cases))
