"""Plain script: python test_price_cut_timing.py"""
from scrapers import price_cut_timing as pct

mk = lambda title: "m:x" if title.startswith("x") else ("m:z" if title.startswith("z") else None)


def rows_for(gid, title, pts):
    return [(gid, title, at, v) for at, v in pts]


# first_cut_days
assert pct.first_cut_days([("2026-11-01T00:00:00+00:00", 100), ("2026-11-05T00:00:00+00:00", 90)]) == 4
assert pct.first_cut_days([("2026-11-01T00:00:00+00:00", 100), ("2026-11-05T00:00:00+00:00", 110)]) is None
assert pct.first_cut_days([("2026-11-01T00:00:00+00:00", 100)]) is None
# a rise then a cut still counts the cut vs the FIRST price
assert pct.first_cut_days([("2026-11-01T00:00:00+00:00", 100), ("2026-11-02T00:00:00+00:00", 120),
                           ("2026-11-08T00:00:00+00:00", 95)]) == 7

# compute: 5 cut listings at 3 days -> reported; 4 -> not
rows = []
for i in range(5):
    rows += rows_for(f"a{i}", "x mic", [("2026-11-01T00:00:00+00:00", 100), ("2026-11-04T00:00:00+00:00", 90)])
for i in range(4):
    rows += rows_for(f"b{i}", "z mic", [("2026-11-01T00:00:00+00:00", 100), ("2026-11-09T00:00:00+00:00", 90)])
rows += rows_for("c", "x mic", [("2026-11-01T00:00:00+00:00", 100)])  # never cut: ignored
out = pct.compute(rows, mk)
assert out == {"m:x": {"days": 3, "n": 5}}, out
assert pct.compute(rows[:8], mk) == {}  # too few samples
assert "~3 days" in pct.line(out["m:x"])
assert "~1 day " in pct.line({"days": 1, "n": 5})
assert pct.line(None) == ""
print("ok")
