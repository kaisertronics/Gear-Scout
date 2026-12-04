"""Item 482: Offers page 'Try this instead'."""
from scrapers.try_instead import pick


def _key(t):
    t = t.lower()
    return "1073" if "1073" in t else ("la2a" if "la-2a" in t else None)


def _ad(url, price, seller="s", title="Neve 1073 preamp", **kw):
    d = {"title": title, "url": url, "price": price, "seller": seller, "source_name": "Reverb - US"}
    d.update(kw)
    return d


def _offer(reply="declined", **kw):
    d = {"id": "o1", "url": "http://x/own", "title": "Neve 1073", "seller": "Bob", "reply": reply}
    d.update(kw)
    return d


def test_cheapest_two_other_sellers():
    rows = [_ad("a", 1500, "s1"), _ad("b", 1200, "s2"), _ad("c", 1300, "s3")]
    out = pick([_offer()], rows, _key)
    assert [x["url"] for x in out["o1"]] == ["b", "c"]


def test_skips_same_url_and_same_seller():
    rows = [_ad("http://x/own", 900, "s1"), _ad("b", 1000, "Bob"), _ad("c", 1100, "s2"), _ad("d", 1200, "s2")]
    out = pick([_offer()], rows, _key)
    assert [x["url"] for x in out["o1"]] == ["c"]


def test_only_declined_or_no_reply():
    rows = [_ad("a", 1000)]
    assert pick([_offer("accepted")], rows, _key) == {}
    assert pick([_offer("countered")], rows, _key) == {}
    assert "o1" in pick([_offer("no_reply")], rows, _key)


def test_budget_sold_and_other_model_excluded():
    rows = [_ad("a", 2500), _ad("b", 900, sold=1), _ad("c", 900, hidden=1),
            _ad("d", 900, title="Universal LA-2A"), _ad("e", 0)]
    assert pick([_offer()], rows, _key) == {}


def test_nothing_fresh_shows_nothing():
    assert pick([_offer()], [], _key) == {}
