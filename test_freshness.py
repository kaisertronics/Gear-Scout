from datetime import datetime, timedelta, timezone

from scrapers import freshness as F

NOW = datetime(2026, 11, 7, 18, tzinfo=timezone.utc)


def ago(**kw):
    return (NOW - timedelta(**kw)).isoformat()


def ad(**kw):
    r = {"url": "u", "title": "Neumann U87 Ai microphone", "source_name": "Reverb — All Used", "seller": "sam",
         "first_seen": ago(hours=2), "last_seen": ago(hours=1)}
    r.update(kw)
    return r


def why(r, **kw):
    return F.why_stale(r, NOW, relist_first=kw.pop("first", {}), telex=kw.pop("telex", False), **kw)


def test_fresh_ad_passes():
    assert why(ad()) == ""


def test_post_date_beats_first_seen():
    assert why(ad(posted_at=ago(days=40))) == "posted too long ago"
    assert why(ad(posted_at=ago(days=6))) == ""  # Reverb: 7 days
    assert why(ad(source_name="FB Marketplace — Seattle", posted_at=ago(days=4))) == "posted too long ago"


def test_telex_items_get_a_little_longer():
    r = ad(source_name="Craigslist — Seattle", posted_at=ago(days=5))
    assert why(r) and why(r, telex=True) == ""


def test_sold_hidden_and_not_live():
    assert why(ad(sold=1)) == "sold or pending"
    assert why(ad(hidden=1)) == "hidden"
    assert why(ad(first_seen=ago(days=2), last_seen=ago(days=2))) == "not confirmed live in 24 hours"
    assert why(ad(first_seen=ago(days=2), last_seen=ago(days=2), confirmed_live_at=ago(hours=3))) == ""


def test_relist_of_an_old_ad():
    first = {(F._norm("Neumann U87 Ai microphone"), "sam"): ago(days=30)}
    assert why(ad(), first=first) == "relist of an older ad"
    assert why(ad(seller="pat"), first=first) == ""


def test_auctions_and_price_cuts_only_need_to_be_live():
    assert why(ad(source_name="HiBid", posted_at=ago(days=40))) == ""
    assert why(ad(posted_at=ago(days=40)), live_only=True) == ""
    assert why(ad(sold=1), live_only=True) == "sold or pending"


def test_a_link_stored_twice_uses_the_earliest_post_date():
    a = ad(posted_at=None)
    b = ad(posted_at=ago(days=40), description="B-Stock")
    assert why(F._merge(a, b)) == "posted too long ago"
