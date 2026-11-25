import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scrapers import push_log

assert push_log.push_type("Price cut: Neve 1073") == "Price drop"
assert push_log.push_type("Price drop on SM7B") == "Price drop"
assert push_log.push_type("\U0001F3A4 Mic Focus: U87") == "Mic"
assert push_log.push_type("Auction ending soon") == "Auction"
assert push_log.push_type("Wanted: API 512c") == "Wanted"
assert push_log.push_type("New: Distressed Neve") == "Wanted"
assert push_log.push_type("Sellers you watch listed: something") == "Seller watch"
assert push_log.push_type("Still thinking about this one?") == "Star nudge"
assert push_log.push_type("Facebook needs attention") == "System"
assert push_log.push_type("Gear Scout test") == "System"
assert push_log.push_type("Hello") == "Other"
assert push_log.push_type(None) == "Other"

d = "http://gs.example:8420/listing?id=5"
assert push_log.is_dashboard_url(d, "http://gs.example:8420")
assert not push_log.is_dashboard_url("https://reverb.com/item/1", "http://gs.example:8420")
assert push_log.tag_url(d, 7) == d + "&gspush=7"
assert push_log.tag_url("http://gs.example/", 3) == "http://gs.example/?gspush=3"

tmp = tempfile.mkdtemp()
dbfile = os.path.join(tmp, "t.db")
push_log._conn = lambda: sqlite3.connect(dbfile)

assert push_log.summary() == []
a = push_log.log_sent("Price cut: A")
b = push_log.log_sent("Price cut: B")
c = push_log.log_sent("Wanted: C")
push_log.log_sent("Wanted: D")
push_log.log_sent("Wanted: E")
push_log.mark_opened(a)
push_log.mark_opened(a)  # second open changes nothing
push_log.mark_opened("junk")  # never raises
push_log.mark_opened(c)
push_log.forget(b)
s = push_log.summary(14)
assert s == [{"type": "Wanted", "sent": 3, "opened": 1}, {"type": "Price drop", "sent": 1, "opened": 1}], s
print("push_log tests passed")
