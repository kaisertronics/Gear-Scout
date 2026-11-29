from datetime import datetime, timedelta, timezone
from scrapers import home_recheck_age as h

now = datetime(2026, 11, 28, 12, 0, tzinfo=timezone.utc)
def ago(hrs):
    return (now - timedelta(hours=hrs)).isoformat()

rows = [{"url": "a"}, {"url": "b"}, {"url": "c"}, {"url": "d"}, {"url": "e"}, {"url": "f"}, {"url": None}, {}, 5]
m = {"a": ago(2), "b": ago(30), "c": None, "d": "garbage", "e": ago(100).replace("+00:00", ""), "f": ago(23)}
r = h.summarize(rows, m, now=now)
# a fresh, f fresh; b stale; c never; d unreadable -> never; e stale (naive=UTC); None url and {} never
assert r["total"] == 8, r
assert r["never"] == 4, r
assert r["stale"] == 6, r
assert r["oldest_hours"] == 100, r

fresh = h.summarize([{"url": "a"}], {"a": ago(1)}, now=now)
assert fresh == {"total": 1, "stale": 0, "never": 0, "oldest_hours": None}, fresh
assert h.summarize([], {}, now=now) == {"total": 0, "stale": 0, "never": 0, "oldest_hours": None}
assert h.summarize(None, None, now=now)["total"] == 0
print("PASS")
