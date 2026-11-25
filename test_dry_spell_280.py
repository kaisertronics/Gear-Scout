import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import dry_spell as d

now = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)


def ago(n):
    return (now - timedelta(days=n)).isoformat()


# starred recently, never starred, or junk: say nothing
assert d.explain(ago(3), now, 40, 62, 120, 80) is None
assert d.explain(ago(6), now, 40, 62, 120, 80) is None
assert d.explain(None, now, 40, 62, 120, 80) is None
assert d.explain("junk", now, 40, 62, 120, 80) is None

s = d.explain(ago(9), now, 40, 62, 120, 80)
assert s == "No stars in 9 days. Fresh ads: 40 this week vs 62 before (down). Hides: 120 vs 80 (up).", s

s = d.explain(ago(7), now, 50, 50, 10, 10, 800, 1000)
assert "No stars in 7 days." in s and "(same)" in s
assert "Typical price: $800 vs $1000 (down)." in s

# zero before: up; both zero: same
assert "Hides: 5 vs 0 (up)" in d.explain(ago(10), now, 1, 1, 5, 0)
assert "Hides: 0 vs 0 (same)" in d.explain(ago(10), now, 1, 1, 0, 0)

assert d.price_value("$1,250.00") == 1250.0
assert d.price_value("") is None
assert d.price_value(None) is None
assert d.price_value("free") is None
print("dry spell 280 OK")
