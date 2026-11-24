from scrapers.cut_streak import count_cuts, label

assert label([(1, 1000), (2, 900), (3, 800)]) == "Cut twice"
assert label([(1, 1000), (2, 900), (3, 800), (4, 700)]) == "Cut 3 times"
assert label([(1, 1000), (2, 900)]) == ""
assert label([(1, 1000), (2, 1100), (3, 900)]) == ""
assert label([(1, 1000), (2, 1000), (3, 1000)]) == ""
assert label([]) == ""
assert label(None) == ""
assert label([(1, 1000), (2, None), (3, 900), (4, 0), (5, 800)]) == "Cut twice"
assert count_cuts([(1, None), (2, None)]) == 0
print("ok")
