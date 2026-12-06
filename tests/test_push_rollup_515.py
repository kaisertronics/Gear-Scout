"""Plain script: python3 tests/test_push_rollup_515.py"""
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers.push_rollup import build

now = datetime(2026, 12, 5, 12, 30, tzinfo=timezone.utc)
rows = [
    ("2026-12-05T12:10:00+00:00", "A"), ("2026-12-05T12:20:00+00:00", "B"),
    ("2026-12-05T12:05:00+00:00", "C"), ("2026-12-05T12:01:00+00:00", "D"),
    ("2026-12-05T09:15:00+00:00", "E"),
    ("2026-12-03T09:15:00+00:00", "old"),
    ("bad", "x"),
]
r = build(rows=rows, now=now)
assert r["sent"] == 5 and r["rollups"] == 2 and not r["empty"], r
assert r["hours"][0]["top"] == ["B", "A", "C"], r
assert r["hours"][0]["sent"] == 4
e = build(rows=[], now=now)
assert e["empty"] and e["sent"] == 0 and e["rollups"] == 0
print("ok")
