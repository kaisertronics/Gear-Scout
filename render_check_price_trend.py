from scrapers import price_trend as p

# 4 prices 70-100 days ago at ~100, 4 prices in the last 30 days at ~125 -> up 25%
rows = [(70, 100), (80, 98), (90, 102), (100, 100), (5, 125), (10, 124), (20, 126), (30, 125)]
assert p.rise_percent(rows) == 25, p.rise_percent(rows)
assert p.format_line(25) == "Used price up 25% in 60 days"

# too few in a window
assert p.rise_percent(rows[:7]) is None

# rise under 15%
flat = [(70, 100), (80, 100), (90, 100), (100, 100), (5, 110), (10, 110), (20, 110), (30, 110)]
assert p.rise_percent(flat) is None

# junk prices (under 40% of overall median) are ignored: 3 real recent + junk would not count
junk = [(70, 100), (80, 100), (90, 100), (100, 100), (5, 125), (10, 125), (20, 125), (30, 10)]
assert p.rise_percent(junk) is None

# falling prices
assert p.rise_percent([(70, 100), (80, 100), (90, 100), (100, 100), (5, 80), (10, 80), (20, 80), (30, 80)]) is None

# card lookup with a given index, and bad input
assert p.price_trend({"title": "Neumann U87 Ai"}, index={}) == ""
assert p.price_trend(None) == ""
print("ok")
