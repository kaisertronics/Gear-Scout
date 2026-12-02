import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scrapers import sold_nearby

NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)


def _iso(days):
    return (NOW - timedelta(days=days)).isoformat()


def _stats(rows):
    return sold_nearby.compute(rows, now=NOW)


def test_recent_sale_gives_note():
    stats = _stats([("u1", "Neumann U87 Ai microphone", _iso(3))])
    ad = {"title": "Neumann U87ai mic", "url": "u2", "source_name": "Craigslist Seattle"}
    assert sold_nearby.note_for(ad, stats=stats, now=NOW) == "similar one sold 3 days ago"


def test_old_sale_ignored():
    assert _stats([("u1", "Neumann U87 Ai microphone", _iso(20))]) == {}


def test_newest_event_wins_and_today_wording():
    stats = _stats([("u1", "Neumann U87 Ai microphone", _iso(9)),
                    ("u3", "Neumann U87 Ai microphone", _iso(0))])
    ad = {"title": "Neumann U87ai", "url": "u2", "source_name": "FB Marketplace"}
    assert sold_nearby.note_for(ad, stats=stats, now=NOW) == "similar one sold today"


def test_one_day_wording():
    assert sold_nearby.text_for(1) == "similar one sold 1 day ago"


def test_other_model_no_note():
    stats = _stats([("u1", "Neumann U87 Ai microphone", _iso(3))])
    ad = {"title": "Neumann TLM 103", "url": "u2", "source_name": "Craigslist Seattle"}
    assert sold_nearby.note_for(ad, stats=stats, now=NOW) == ""


def test_not_for_itself_sold_or_shipped_sites():
    stats = _stats([("u1", "Neumann U87 Ai microphone", _iso(3))])
    same = {"title": "Neumann U87 Ai", "url": "u1", "source_name": "Craigslist Seattle"}
    sold = {"title": "Neumann U87 Ai", "url": "u9", "source_name": "Craigslist Seattle", "sold": 1}
    ebay = {"title": "Neumann U87 Ai", "url": "u8", "source_name": "eBay"}
    for ad in (same, sold, ebay):
        assert sold_nearby.note_for(ad, stats=stats, now=NOW) == ""


def test_bad_data_never_raises():
    assert _stats([("u1", None, "garbage"), ("u2", "Neumann U87", None)]) == {}
    assert sold_nearby.note_for(None, stats={}, now=NOW) == ""


def test_local_page_renders():
    import dashboard
    c = dashboard.app.test_client()
    with c.session_transaction() as s:
        s["authenticated"] = True
    r = c.get("/meetup", headers={"X-GearScout-Test": "1"})
    assert r.status_code == 200


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
