from scrapers.term_suggester import suggest

titles = [
    "Vintage Neumann U87 Condenser Microphone with case",
    "Mint AKG C12 tube microphone",
    "AKG C12 Vintage pair",
    "Universal Audio 1176 compressor used",
    "Sennheiser MD421 black",
]
r = suggest(titles, ["neumann u87"])
assert "u87" not in r and "neumann" not in r, r
assert r[0] == "c12", r
assert "1176" in r and "md421" in r
for filler in ("microphone", "tube", "vintage", "mint", "with", "case", "black", "pair", "used"):
    assert filler not in r, filler
assert r == sorted(r, key=lambda w: (-sum(w in t.lower() for t in titles), w)), r
assert len(suggest(titles, [], limit=3)) == 3
assert suggest([], ["x"]) == [] and suggest(None, None) == []
print("PASS")
