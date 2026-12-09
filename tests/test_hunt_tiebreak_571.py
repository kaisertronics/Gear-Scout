from scrapers import hunt_board as HB


def _card(url, price, age):
    c = {"url": url, "hunt": {"price": price, "pair": False}}
    if age is not None:
        c["age_days"] = age
    return c


def test_same_price_freshest_first():
    cards = [_card("a", 1000, 5), _card("b", 1000, 1), _card("c", 1000, 3)]
    HB.age_tiebreak(cards)
    assert [c["url"] for c in cards] == ["b", "c", "a"]


def test_price_still_wins():
    cards = [_card("a", 1200, 0), _card("b", 900, 9)]
    HB.age_tiebreak(cards)
    assert [c["url"] for c in cards] == ["b", "a"]


def test_missing_age_last():
    cards = [_card("a", 1000, None), _card("b", 1000, 7), _card("c", 1000, 0)]
    HB.age_tiebreak(cards)
    assert [c["url"] for c in cards] == ["c", "b", "a"]


def test_backup_follows_new_order():
    cards = [_card("a", 1000, 4), _card("b", 1000, 1)]
    cards[0]["hunt"]["backup"] = True
    HB.age_tiebreak(cards)
    assert cards[0]["url"] == "b"
    assert not cards[0]["hunt"].get("backup")
    assert cards[1]["hunt"].get("backup") is True


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
