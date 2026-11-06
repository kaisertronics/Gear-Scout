from datetime import datetime, timedelta, timezone

from scrapers import local_deals as L

NOW = datetime(2026, 11, 6, tzinfo=timezone.utc)


def ago(**kw):
    return (NOW - timedelta(**kw)).isoformat()

HOME = (0.0, 0.0)
PLACES = {"Near": (0.0, 10.0), "Far": (0.0, 40.0)}


def run(rows, radius=25):
    return [r["url"] for r in L.pick(rows, HOME, radius, PLACES.get, lambda a, b: b[1], lambda r: r.get("cost"), NOW)]


def ad(url, location="Near", cost=500):
    return {"url": url, "location": location, "cost": cost, "first_seen": ago(hours=1)}


def test_keeps_only_near_in_budget_ads_in_order():
    rows = [ad("new"), ad("far", "Far"), ad("cheap", cost=99), ad("dear", cost=2001), ad("old", cost=2000)]
    assert run(rows) == ["new", "old"]


def test_skips_ads_it_cannot_place_or_price():
    assert run([ad("x", None), ad("y", "Nowhere"), ad("z", cost=None)]) == []


def test_radius_and_duplicate_links():
    assert run([ad("a", "Far"), ad("a", "Far")], radius=50) == ["a"]


def test_no_home_shows_nothing():
    assert L.pick([ad("a")], None, 25, PLACES.get, lambda a, b: 0, lambda r: 500, NOW) == []


def test_area_defaults_and_bad_radius():
    assert L.area({}) == {"zip": "98026", "radius": 25}
    assert L.area({"local_zip": "98101", "local_radius_miles": "x"}) == {"zip": "98101", "radius": 25}


def test_seller_post_date_beats_first_seen():
    old = dict(ad("old"), posted_at=ago(days=20))
    assert run([old]) == []


def test_unknown_post_date_uses_first_seen():
    assert run([dict(ad("old"), first_seen=ago(days=4)), dict(ad("new"), first_seen=ago(days=2))]) == ["new"]


def test_newest_post_first():
    rows = [dict(ad("b"), posted_at=ago(days=2)), dict(ad("a"), posted_at=ago(hours=2))]
    assert run(rows) == ["a", "b"]


def test_confirmed_within_a_day():
    assert L.confirmed({"first_seen": ago(hours=3)}, NOW)
    assert L.confirmed({"first_seen": ago(days=2), "confirmed_live_at": ago(hours=23)}, NOW)
    assert L.confirmed({"first_seen": ago(days=2), "last_seen": ago(hours=1)}, NOW)
    assert not L.confirmed({"first_seen": ago(days=2), "last_seen": ago(days=2)}, NOW)
