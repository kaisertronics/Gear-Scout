from datetime import datetime, timezone

from scrapers import return_window as rw

assert rw.window_for("Reverb")[0] == 14
assert rw.window_for("eBay")[0] == 30
assert rw.window_for("Facebook Marketplace")[0] == 0
assert rw.window_for("Craigslist")[0] == 0
assert "no returns" in rw.window_for("Craigslist")[1].lower()

now = datetime(2026, 11, 12, 12, 0, tzinfo=timezone.utc)
c = rw.clock("eBay", "2026-11-01T10:00:00+00:00", now)
assert str(c["test_by"]) == "2026-11-29", c   # Nov 1 + 30 - 2
assert c["days_left"] == 17
c = rw.clock("Reverb", "2026-11-10T10:00:00Z", now)
assert str(c["test_by"]) == "2026-11-22", c   # + 12
c = rw.clock("Facebook", "2026-11-10T10:00:00+00:00", now)
assert c["days"] == 0 and str(c["test_by"]) == "2026-11-12"
assert rw.clock("eBay", "garbage", now)["test_by"] is None

rows = rw.open_clocks([
    {"status": "sold", "source": "eBay", "at": "2026-11-01T00:00:00+00:00"},
    {"status": "bought", "source": "eBay", "at": "2026-11-01T00:00:00+00:00", "title": "A"},
    {"status": "bought", "source": "Reverb", "at": "2026-11-01T00:00:00+00:00", "title": "B"},
], now)
assert [r["title"] for r in rows] == ["B", "A"], rows
print("ok")
