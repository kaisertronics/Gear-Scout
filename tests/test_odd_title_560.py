from scrapers import odd_title as OT


def L(title, price, ref=None, **kw):
    d = {"title": title, "price": price}
    if ref is not None:
        d["comp"] = {"ref": ref, "pct": 50}
    d.update(kw)
    return d


def test_typo_fires():
    assert OT.check(L("Shure xm7 microphone", "$185", "$350"))


def test_price_fires():
    assert OT.check(L("Telefunken D77 microphone", "$70", "$650"))


def test_normal_does_not_fire():
    assert OT.check(L("Shure SM7B", "$300", "$350")) is None
    assert OT.check(L("Shure SM57", "$80", "$100")) is None


def test_no_comp_no_price_hint():
    assert OT.check(L("Telefunken D77 microphone", "$70")) is None


def test_pair_and_garbage_safe():
    assert OT.check(L("Pair of Neumann U87", "$70", "$650")) is None
    assert OT.check(None) is None
    assert OT.check({"title": None, "price": "x", "comp": 5}) is None
