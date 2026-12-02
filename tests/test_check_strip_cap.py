from scrapers import check_strip_cap as c


def card(price, used=None, **kw):
    return dict({"title": "x", "price": price, "mic": {"used": used, "ref": used, "delivered": price}}, **kw)


def test_over_5000_dropped():
    assert c.too_pricey(card(11199, 6484))
    assert c.too_pricey(card(5001))


def test_over_comp_dropped():
    assert c.too_pricey(card(1300, 1000))


def test_normal_kept():
    assert not c.too_pricey(card(900, 1000))
    assert not c.too_pricey(card(1100, 1000))
    assert not c.too_pricey(card(800))  # no comp: kept


def test_starred_and_auction_kept():
    assert not c.too_pricey(card(9000, 1000, favorite=True))
    assert not c.too_pricey(card(9000, 1000, is_auction=True))
    assert not c.too_pricey(card(9000, 1000, description="Auction ends soon"))


def test_fails_open():
    assert not c.too_pricey(None)
    assert not c.too_pricey({"price": "abc"})
    assert c.drop_pricey([card(9000), card(500)])[0]["price"] == 500


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
