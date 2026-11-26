"""Item 294: overnight phone-alert hold. No network, no real database."""
import os
import sqlite3
import tempfile

import requests

from scrapers import push_hold, notify, push_log

tmp = os.path.join(tempfile.mkdtemp(), "t.db")
push_hold._conn = lambda: sqlite3.connect(tmp)
push_log._conn = lambda: sqlite3.connect(tmp)

posts = []


class R:
    status_code = 200
    text = ""


requests.post = lambda url, json=None, timeout=None: (posts.append(json), R())[1]

CFG = {"notifications": {"ntfy_topic": "t"}}
NIGHT, DAY = [True], [False]
state = {"night": True}
push_hold.in_hold_hours = lambda cfg: state["night"] and push_hold.hold_hours(cfg) is not None


def count():
    c = sqlite3.connect(tmp)
    try:
        push_hold._ensure(c)
        return c.execute("SELECT COUNT(*) FROM push_hold").fetchone()[0]
    finally:
        c.close()


# holdable types
assert push_hold.is_holdable("Still thinking about this?")
assert push_hold.is_holdable("Sellers you watch: new ad")
assert not push_hold.is_holdable("Something unclassified")
assert not push_hold.is_holdable("Your price: 2 listings at or under your limit")
assert not push_hold.is_holdable("New lowest price: neve 1073")
for t in ("\U0001F3A4 Mic focus: deal", "Price drop: Neve", "Auction ending", "Wanted: LA-2A", "Facebook paused"):
    assert not push_hold.is_holdable(t), t
assert not push_hold.is_holdable("Still thinking test")

# held inside hours
assert notify.send_push(CFG, "Still thinking: SM7B", "msg", "http://x/1") is True
assert notify.send_push(CFG, "Sellers you watch: Bob", "msg2", "http://x/2") is True
assert posts == [] and count() == 2

# mic never held
notify.send_push(CFG, "\U0001F3A4 Mic focus: U47", "m", None)
assert len(posts) == 1 and count() == 2

# flush does nothing inside hours
posts.clear()
assert push_hold.flush(CFG) is False and posts == []

# flush sends exactly one push outside hours
state["night"] = False
assert push_hold.flush(CFG) is True
assert len(posts) == 1, posts
assert posts[0]["title"] == "Overnight: 2 alerts"
assert posts[0]["message"].splitlines() == ["Still thinking: SM7B", "Sellers you watch: Bob"]
assert posts[0]["click"].startswith("http://x/1")
assert count() == 0
posts.clear()
assert push_hold.flush(CFG) is False and posts == []

# disabled via false: sent immediately
state["night"] = True
off = {"notifications": {"ntfy_topic": "t", "push_hold_hours": False}}
assert push_hold.hold_hours(off) is None
assert notify.send_push(off, "Still thinking: X", "m") is True
assert len(posts) == 1 and count() == 0
assert push_hold.hold_hours(CFG) == (23, 7)

print("ALL OK")
