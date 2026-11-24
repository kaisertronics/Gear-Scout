"""Sell-side timing slice 1: best_month on synthetic rows. Run: python test_sell_timing_238.py"""
from scrapers.sell_timing import best_month, hint_for

rows = [(1000, "2026-03-02"), (1100, "2026-03-15"), (1200, "2025-03-20"),
        (800, "2026-06-01"), (900, "2026-07-01"), (950, "2026-07-09")]
b = best_month(rows)
assert b and b["month"] == 3 and b["name"] == "March" and b["median"] == 1100 and b["n"] == 6, b

# under 5 prices -> nothing
assert best_month(rows[:4]) is None
assert best_month([]) is None and best_month(None) is None

# all in one month -> nothing
assert best_month([(100 + i, "2026-05-%02d" % (i + 1)) for i in range(6)]) is None

# bad rows are skipped, not fatal
junk = rows + [(None, "2026-01-01"), ("x", "2026-01-01"), (500, ""), (500, "2026-13-01"), (-5, "2026-02-01")]
assert best_month(junk)["n"] == 6

# tie on median: more sales wins
t = [(100, "2026-01-01"), (100, "2026-01-02"), (100, "2026-02-01"), (100, "2026-02-02"), (100, "2026-02-03")]
assert best_month(t)["month"] == 2

# hint_for never raises, even with junk
assert hint_for("") is None
assert hint_for(None) is None
print("ok")
