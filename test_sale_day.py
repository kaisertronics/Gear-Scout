"""Tests for scrapers/sale_day.py and the /starred-new page."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import datetime, timezone
from scrapers import sale_day as SD


def stamp(day):
    # noon UTC; astimezone() stays on the same weekday for nearly every timezone
    return datetime(2026, 11, day, 12, 0, tzinfo=timezone.utc).isoformat()


# Nov 3, 10, 17 2026 are Tuesdays
tues = [stamp(3), stamp(3), stamp(10), stamp(10), stamp(17), stamp(17), stamp(17)]
mixed = tues + [stamp(5), stamp(6), stamp(7), stamp(8), stamp(9)]

p = SD.pattern(tues, "Usually posted on", "ad")
assert p and p["day"] == "Tuesdays" and p["count"] == 7 and p["total"] == 7, p
assert p["text"] == "Usually posted on Tuesdays (7 of 7 ads)", p["text"]

p2 = SD.pattern(mixed, "Usually posted on", "ad")
assert p2 and p2["text"] == "Usually posted on Tuesdays (7 of 12 ads)", p2

assert SD.pattern(tues[:4], "Usually posted on", "ad") is None  # fewer than 5
assert SD.pattern([stamp(i) for i in range(2, 9)], "x", "ad") is None  # evenly spread
assert SD.pattern(["garbage", None, ""], "x", "ad") is None

ads = [("Neve 1073 preamp", s) for s in tues] + [("Shure SM7B", stamp(4))] * 2
drops = [("Neve 1073 preamp", stamp(4))] * 5
out = SD.build(ads, drops, ["neve", "shure"], lambda t: "neve" if "Neve" in t else ("shure" if "Shure" in t else None))
assert "shure" not in out, out
assert out["neve"]["arrive"]["day"] == "Tuesdays"
assert out["neve"]["drop"]["day"] == "Wednesdays", out["neve"]["drop"]
assert SD.build([], [], ["neve"], lambda t: None) == {}

# Real page render
try:
    import dashboard
    app = dashboard.app
    c = app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/starred-new", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200, r.status_code
    print("starred-new 200,", "sale-day block shown" if b"Best day to watch" in r.data else "no sale-day block (not enough data)")
except ImportError as e:
    print("page check skipped:", e)

print("ALL OK")
