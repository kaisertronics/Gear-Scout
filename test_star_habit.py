"""Synthetic-data test for scrapers/star_habit.py (no database, no network)."""
import os
import sys
from datetime import timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import star_habit as SH

# no timestamps: friendly note, no error
r = SH.summarize([{"posted_at": "2026-11-01T10:00:00+00:00"}])
assert r["ok"] is False and r["note"], r
assert SH.summarize([])["ok"] is False
assert SH.summarize(None)["ok"] is False

# 2026-11-16 is a Monday; use UTC so the test doesn't depend on the computer's zone
rows = [
    {"starred_at": "2026-11-16T20:00:00+00:00", "posted_at": "2026-11-16T14:00:00+00:00"},   # 6h
    {"starred_at": "2026-11-16T20:30:00+00:00", "first_seen": "2026-11-16T12:30:00+00:00"},  # 8h
    {"starred_at": "2026-11-17T21:00:00+00:00", "posted_at": "2026-11-17T15:00:00+00:00"},   # 6h
    {"starred_at": "garbage"},
]
r = SH.summarize(rows, tz=timezone.utc)
assert r["ok"] and r["count"] == 3, r
assert r["median_age_hours"] == 6.0, r
assert "6 hours old" in r["age_text"], r
assert dict(r["days"])["Monday"] == 2 and dict(r["days"])["Tuesday"] == 1, r
assert dict(r["hours"])["8 PM"] == 2 and dict(r["hours"])["9 PM"] == 1, r
assert any("Monday" in s for s in r["summary"]), r

# stars but no post times
r = SH.summarize([{"starred_at": "2026-11-16T00:00:00+00:00"}], tz=timezone.utc)
assert r["ok"] and r["median_age_hours"] is None and dict(r["hours"])["12 AM"] == 1, r

# find() never raises
assert "ok" in SH.find()
print("star_habit tests passed")
