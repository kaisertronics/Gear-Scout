"""Plain-script tests for scrapers/auction_calendar.py. Run: python3 test_auction_calendar.py"""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from scrapers.auction_calendar import build_ics

PT = ZoneInfo("America/Los_Angeles")
NOW = int(datetime(2026, 11, 23, 12, 0, tzinfo=PT).timestamp())


def fake_countdown(description):
    """Same contract as dashboard.auction_countdown, without importing Flask."""
    m = re.search(r"ends (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", description or "")
    if not m:
        return None
    ts = int(datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=PT).timestamp())
    return {"label": "ended" if ts <= NOW else "1 day left", "ts": ts}


def run(listings, cd=fake_countdown):
    return build_ics(listings, now=NOW, countdown=cd)


future = {"global_id": "ebay:1", "title": "Neve 1073, mint; rack", "url": "https://x.test/1",
          "description": "Auction - ends 2026-11-24 18:30"}
ended = {"global_id": "ebay:2", "title": "Old", "url": "https://x.test/2", "description": "ends 2026-11-20 10:00"}
none = {"global_id": "ebay:3", "title": "Fixed price", "url": "https://x.test/3", "description": "Buy it now"}

out = run([future, ended, none])
assert out.count("BEGIN:VEVENT") == 1, out
assert "UID:ebay:1@gearscout" in out
assert "DTSTART:20261125T023000Z" in out, out  # 18:30 PST = 02:30 UTC next day
assert "DTEND:20261125T030000Z" in out
assert "DTSTAMP:20261123T200000Z" in out
assert "URL:https://x.test/1" in out
assert "TRIGGER:-PT15M" in out and "BEGIN:VALARM" in out
assert "Old" not in out and "Fixed price" not in out
assert out.startswith("BEGIN:VCALENDAR") and out.rstrip().endswith("END:VCALENDAR")

# escaping
assert "SUMMARY:Auction ends: Neve 1073\\, mint\\; rack" in out, out
nl = dict(future, title="Line1\nLine2")
assert "Line1\\nLine2" in run([nl])

# empty feed is still a valid calendar
empty = run([ended, none])
assert "VEVENT" not in empty and "END:VCALENDAR" in empty

print("auction calendar tests passed")
