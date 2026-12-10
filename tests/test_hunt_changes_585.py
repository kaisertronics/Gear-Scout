"""Item 585: Hunt lane line "N new, N gone, N cut since you last opened". Temp sqlite DB, nothing written to the live one.

Run (inside the dashboard container, files copied to /tmp/gs):
    docker exec -w /tmp/gs gear-scout-dashboard python /tmp/gs/tests/test_hunt_changes_585.py
"""
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/tmp/gs")
sys.path.insert(0, ".")
from scrapers import hunt_board as HB  # noqa: E402

now = datetime.now(timezone.utc)
def ago(h):
    return (now - timedelta(hours=h)).isoformat()

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE seen (global_id TEXT, title TEXT, description TEXT, source_name TEXT, url TEXT, first_seen TEXT,"
             " sold INTEGER DEFAULT 0, sold_at TEXT, price_dropped_at TEXT, previous_price TEXT)")
rows = [
    ("1", "Neumann U87 Ai", "", "Craigslist", "http://a/1", ago(2), 0, None, None, None),                # new
    ("2", "Neumann U87 Ai", "", "Craigslist", "http://a/2", ago(100), 1, ago(3), None, None),            # gone
    ("3", "Empress Distressor", "", "Reverb", "http://a/3", ago(100), 0, None, ago(5), "$1500"),         # cut
    ("4", "Empress Distressor", "", "Reverb", "http://a/4", ago(100), 0, None, ago(30), "$1500"),        # cut before last visit
    ("5", "Acoustic guitar", "", "Reverb", "http://a/5", ago(1), 0, None, None, None),                   # not a lane
    ("6", "Neumann U87", "", "Reverb", "http://a/6", ago(24 * 9), 0, None, None, None),                  # older than 7 days
]
conn.executemany("INSERT INTO seen VALUES (?,?,?,?,?,?,?,?,?,?)", rows)
data = HB._change_rows(conn=conn, now=now)
ch = HB.lane_changes(ago(10), rows=data)
assert ch.get("u87") == (1, 1, 0), ch
assert ch.get("distressor") == (0, 0, 1), ch          # ad 4's cut is older than 'since'
assert "u87" in HB.lane_changes(ago(10), rows=data) and len(ch) == 2, ch
ch2 = HB.lane_changes(ago(0.5), rows=data)
assert ch2 == {}, ch2                                  # nothing after the last visit: no lines
assert HB.changes_line((1, 0, 2)) == "1 new, 0 gone, 2 cut since you last opened"
assert HB.changes_line((0, 0, 0)) == "" and HB.changes_line(None) == ""
print("ok")
