"""Item 607: shown-ads memory. Uses a temp database only. Run: python tests/test_shown_ads_607.py"""
import os
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from scrapers import shown_ads

d = tempfile.mkdtemp()
db = os.path.join(d, "t.db")
now = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)

assert shown_ads.record_shown(db, ["a", "b", "b", ""], now, "new") == 2, "writes unique ids"
assert shown_ads.record_shown(db, ["a", "c"], now + timedelta(minutes=30)) == 1, "a within 1h skipped"
assert shown_ads.record_shown(db, {"a": "hot"}, now + timedelta(minutes=90)) == 1, "a again after 1h"

# old rows pruned on write, and by prune()
conn = sqlite3.connect(db)
conn.execute("INSERT INTO home_shown VALUES ('old', ?, 'new')", ((now - timedelta(days=15)).isoformat(),))
conn.commit()
assert shown_ads.record_shown(conn, ["z"], now + timedelta(hours=3)) == 1
assert conn.execute("SELECT COUNT(*) FROM home_shown WHERE ad_id='old'").fetchone()[0] == 0, "old pruned on write"
conn.execute("INSERT INTO home_shown VALUES ('old2', ?, 'new')", ((now - timedelta(days=20)).isoformat(),))
conn.commit()
assert shown_ads.prune(conn, now + timedelta(hours=3)) == 1
assert conn.execute("SELECT COUNT(*) FROM home_shown").fetchone()[0] == 5
conn.close()
assert shown_ads.record_shown(db, [], now) == 0

print("OK shown_ads 607")
