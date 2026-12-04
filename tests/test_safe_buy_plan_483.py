"""Item 483: safe-buy plan for Facebook/Craigslist ads over $800 (text only)."""
from scrapers.safe_buy_plan import plan, escrow_fee


def test_five_steps_for_fb_and_cl():
    for src in ("Facebook Marketplace - Seattle", "Craigslist — Portland"):
        p = plan(1200, src)
        assert isinstance(p, list) and len(p) == 5
        assert "video" in p[0].lower()
        assert "gift card" in p[1].lower() and "Goods & Services" in p[1]
        assert "public" in p[3].lower()
        assert "insured" in p[4].lower()


def test_other_sources_and_cheap_ads_get_nothing():
    assert plan(1200, "Reverb") is None
    assert plan(1200, "eBay") is None
    assert plan(800, "Craigslist") is None
    assert plan(500, "Facebook Marketplace") is None
    assert plan(None, "Craigslist") is None
    assert plan(0, "Craigslist") is None
    assert plan(1200, None) is None


def test_escrow_estimate():
    assert escrow_fee(2000) == 65
    assert escrow_fee(900) == 29
    assert escrow_fee(100) == 25
    assert "about $65" in plan(2000, "Craigslist")[2]


def test_string_price_ok():
    assert plan("$1,500", "Craigslist") is not None
    assert plan("abc", "Craigslist") is None


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
