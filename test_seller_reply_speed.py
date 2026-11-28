import sys
sys.path.insert(0, "/tmp/gs")
from scrapers.seller_reply_speed import speed_hours, speed_tag

A = "2026-11-01T10:00:00+00:00"
LOG = [
    {"id": "1", "at": A, "source": "Reverb", "seller": "bob", "reply": "accepted", "replied_at": "2026-11-01T14:00:00+00:00"},
    {"id": "2", "at": A, "source": "Reverb", "seller": "ann", "reply": "no_reply"},
    {"id": "3", "at": A, "source": "eBay", "seller": "dan", "reply": "declined"},
    {"id": "4", "at": A, "source": "eBay", "seller": "eve", "reply": "countered", "replied_at": "garbage"},
    {"id": "5", "at": A, "source": "eBay", "seller": "fay", "reply": "accepted", "replied_at": "2026-11-02T08:00:00+00:00"},
    {"id": "6", "at": A, "source": "eBay", "seller": "gus", "reply": "accepted", "replied_at": "2026-11-01T10:20:00+00:00"},
    {"id": "7", "at": A, "source": "eBay", "seller": "hal", "reply": "accepted", "replied_at": "2026-11-03T10:00:00+00:00"},
    {"id": "8", "at": A, "source": "eBay", "seller": "ivy", "reply": "accepted", "replied_at": "2026-11-08T10:00:00+00:00"},
]
bad = 0


def check(name, got, want):
    global bad
    ok = got == want
    if not ok:
        bad += 1
    print("ok  " if ok else "FAIL", name, "" if ok else (got, want))


check("bob few hours", speed_tag(LOG, "bob", "Reverb — Used"), "usually replies within a few hours")
check("fay a day", speed_tag(LOG, "fay", "eBay"), "usually replies within a day")
check("gus hour", speed_tag(LOG, "gus", "eBay"), "usually replies within an hour")
check("hal days", speed_tag(LOG, "hal"), "usually replies within a few days")
check("ivy slow", speed_tag(LOG, "ivy"), "usually slow to reply")
check("ann no reply", speed_tag(LOG, "ann"), None)
check("dan no timestamp", speed_tag(LOG, "dan"), None)
check("eve bad timestamp", speed_tag(LOG, "eve"), None)
check("wrong source", speed_tag(LOG, "bob", "eBay"), None)
check("unknown seller", speed_tag(LOG, "zed"), None)
check("no seller", speed_tag(LOG, None), None)
check("empty/None/junk", (speed_tag([], "bob"), speed_tag(None, "bob"), speed_tag(["x", None], "bob")), (None, None, None))
check("median of two", speed_hours(LOG + [dict(LOG[0], id="9", replied_at="2026-11-01T20:00:00+00:00")], "bob"), 7.0)
print("FAILED" if bad else "ALL OK")
sys.exit(1 if bad else 0)
