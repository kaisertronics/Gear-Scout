from scrapers import relisted_cheaper as R


def ad(url, price, title="Neumann U87 mic", seller="sam", location=None, when="2026-10-01"):
    return {"url": url, "title": title, "price": price, "seller": seller, "location": location,
            "source_name": "Reverb", "first_seen": when}


def scan(rows):
    return R.scan(rows, lambda t: "u87" if "U87" in (t or "") else None, lambda p: p)


def test_same_seller_same_model_cheaper():
    assert scan([ad("a", 1000), ad("b", 900, title="Neumann U87 mic for sale")]) == {"b": {"was": 1000, "when": "2026-10-01"}}


def test_small_or_no_drop_is_ignored():
    assert scan([ad("a", 1000), ad("b", 980)]) == {}
    assert scan([ad("a", 100), ad("b", 95)]) == {}
    assert scan([ad("a", 900), ad("b", 1000)]) == {}


def test_only_newest_ad_flagged_and_same_link_ignored():
    assert list(scan([ad("a", 1000), ad("b", 900), ad("c", 800)])) == ["c"]
    assert scan([ad("a", 1000), ad("a", 800)]) == {}


def test_different_seller_or_model():
    assert scan([ad("a", 1000), ad("b", 800, seller="pat")]) == {}
    assert scan([ad("a", 1000), ad("b", 800, title="Shure SM7")]) == {}


def test_no_seller_needs_same_title_and_town():
    a = ad("a", 500, title="Vintage tube preamp", seller="", location="Seattle, WA")
    b = ad("b", 400, title="Vintage tube preamp", seller="", location="Seattle, WA @47.6,-122.3")
    c = ad("c", 300, title="Vintage tube preamp", seller="", location="Tacoma, WA")
    assert list(scan([a, b, c])) == ["b"]


def test_same_model_number_but_different_title():
    assert scan([ad("a", 1000), ad("b", 800, title="U87 power supply cable only")]) == {}


def test_dealers_are_skipped():
    rows = [ad(f"x{i}", 1000) for i in range(R.DEALER_ADS)] + [ad("y", 800)]
    assert scan(rows) == {}


def test_chip():
    R._found.clear()
    R._found["u"] = {"was": 500, "when": "2026-10-03T10:00:00+00:00"}
    assert R.chip("u") == {"was": 500, "date": "Oct 3"}
    assert R.chip("other") is None
